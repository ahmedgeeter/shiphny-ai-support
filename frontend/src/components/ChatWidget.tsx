import { API_BASE } from '../utils/constants'
import React, { useState, useRef, useEffect } from 'react'
import { Send, User, Headphones, AlertCircle, MessageCircle, X, RotateCcw } from 'lucide-react'
import { Language } from '../translations'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
}

interface ChatWidgetProps {
  apiStatus: 'checking' | 'online' | 'offline'
}

// The backend runs on a free plan that sleeps when idle, so the first reply
// after a quiet spell can take up to a minute. These notes tell the visitor
// the reply is on its way instead of showing a bare spinner.
const SLOW_REPLY_AFTER_SECONDS = 6
const VERY_SLOW_REPLY_AFTER_SECONDS = 25
const REQUEST_TIMEOUT_MS = 90_000

function pendingNote(seconds: number): string {
  if (seconds >= VERY_SLOW_REPLY_AFTER_SECONDS) return 'ما زلنا نجهّز ردك، شكراً لصبرك 🙏'
  if (seconds >= SLOW_REPLY_AFTER_SECONDS) return 'المساعدة تستعد الآن، والرد في الطريق خلال لحظات ⏳'
  return 'جاري الرد...'
}


export function ChatWidget({ apiStatus }: ChatWidgetProps) {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'welcome',
      role: 'assistant',
      content: 'مرحباً! 👋 أنا سارة، مساعدتك الذكية في شحني.\n\nكيف يمكنني مساعدتك؟',
      timestamp: new Date()
    }
  ])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [failedText, setFailedText] = useState<string | null>(null)
  const [waitSeconds, setWaitSeconds] = useState(0)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isLoading, waitSeconds >= SLOW_REPLY_AFTER_SECONDS, error])

  // Count the seconds while a reply is pending, to pick the note to show.
  useEffect(() => {
    if (!isLoading) {
      setWaitSeconds(0)
      return
    }
    const started = Date.now()
    const timer = setInterval(() => setWaitSeconds(Math.floor((Date.now() - started) / 1000)), 1000)
    return () => clearInterval(timer)
  }, [isLoading])

  const sendMessage = async (userText: string, addToChat: boolean) => {
    if (addToChat) {
      setMessages(prev => [...prev, {
        id: Date.now().toString(),
        role: 'user',
        content: userText,
        timestamp: new Date()
      }])
    }
    setIsLoading(true)
    setError(null)
    setFailedText(null)

    const controller = new AbortController()
    const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS)

    // ── Call Backend API ──
    try {
      const token = localStorage.getItem('token')
      const headers: HeadersInit = { 'Content-Type': 'application/json' }
      if (token) headers['Authorization'] = `Bearer ${token}`

      const response = await fetch(`${API_BASE}/api/chat`, {
        method: 'POST',
        headers,
        body: JSON.stringify({
          message: userText,
          session_id: sessionId
        }),
        signal: controller.signal
      })

      if (!response.ok) throw new Error('Failed to get response')
      const data = await response.json()
      if (data.session_id) setSessionId(data.session_id)

      setMessages(prev => [...prev, {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: data.response,
        timestamp: new Date()
      }])
    } catch (err) {
      setFailedText(userText)
      setError(
        err instanceof DOMException && err.name === 'AbortError'
          ? 'الرد تأخر أكثر من المعتاد. اضغط "إعادة المحاولة" وسنرد عليك فوراً.'
          : 'عذراً، حدث خطأ. يرجى المحاولة مرة أخرى.'
      )
    } finally {
      clearTimeout(timeout)
      setIsLoading(false)
    }
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!input.trim() || isLoading) return
    const userText = input.trim()
    setInput('')
    sendMessage(userText, true)
  }

  const handleRetry = () => {
    if (failedText && !isLoading) sendMessage(failedText, false)
  }

  return (
    <div className="w-full max-w-2xl mx-auto h-[min(580px,calc(100vh-12rem))] bg-white rounded-2xl shadow-lg border border-gray-200 overflow-hidden flex flex-col">
      {/* Header */}
      <div className="flex-shrink-0 px-4 sm:px-6 py-4 bg-red-600">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 sm:w-12 sm:h-12 bg-white/20 rounded-full flex items-center justify-center">
            <Headphones className="w-5 h-5 sm:w-6 sm:h-6 text-white" />
          </div>
          <div>
            <h2 className="text-base sm:text-lg font-semibold text-white">سارة - مساعدة العملاء</h2>
            <p className="text-white/80 text-xs sm:text-sm flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${apiStatus === 'online' ? 'bg-green-400 animate-pulse' : 'bg-yellow-300'}`} />
              {apiStatus === 'online' ? 'متصل الآن' : 'الخادم يستعد، أول رد قد يستغرق دقيقة'}
            </p>
          </div>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-3 sm:p-4 space-y-3 bg-gray-50" dir="rtl">
        {messages.map(msg => (
          <div key={msg.id} className={`flex gap-2 items-end ${msg.role === 'user' ? 'flex-row' : 'flex-row-reverse'}`}>
            <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${msg.role === 'user' ? 'bg-gray-200' : 'bg-red-100'}`}>
              {msg.role === 'user' ? <User className="w-4 h-4 text-gray-600" /> : <Headphones className="w-4 h-4 text-red-600" />}
            </div>
            <div className={`max-w-[80%] px-3 py-2.5 rounded-2xl text-sm text-right ${msg.role === 'user' ? 'bg-gray-800 text-white rounded-bl-none' : 'bg-white text-gray-800 border border-gray-200 shadow-sm rounded-br-none'}`}>
              <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
              <span className="text-xs mt-0.5 block opacity-50">
                {msg.timestamp.toLocaleTimeString('ar-EG', { hour: '2-digit', minute: '2-digit' })}
              </span>
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="flex gap-2 flex-row-reverse">
            <div className="w-8 h-8 rounded-full bg-red-100 flex items-center justify-center">
              <Headphones className="w-4 h-4 text-red-600" />
            </div>
            <div className="bg-white px-3 py-2.5 rounded-2xl rounded-br-none border border-gray-200 shadow-sm text-right" role="status" aria-live="polite">
              <div className="flex items-center gap-2">
                <span className="flex gap-1" aria-hidden="true">
                  <span className="w-1.5 h-1.5 rounded-full bg-red-500 animate-bounce [animation-delay:-0.3s]" />
                  <span className="w-1.5 h-1.5 rounded-full bg-red-500 animate-bounce [animation-delay:-0.15s]" />
                  <span className="w-1.5 h-1.5 rounded-full bg-red-500 animate-bounce" />
                </span>
                <span className="text-sm text-gray-600">{pendingNote(waitSeconds)}</span>
              </div>
            </div>
          </div>
        )}

        {error && (
          <div className="flex items-center gap-2 p-3 bg-red-50 text-red-600 rounded-xl text-sm">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <p className="flex-1">{error}</p>
            {failedText && (
              <button onClick={handleRetry} className="flex-shrink-0 flex items-center gap-1 px-2.5 py-1 bg-white border border-red-200 rounded-lg text-xs font-medium hover:bg-red-100 transition-all">
                <RotateCcw className="w-3.5 h-3.5" />
                إعادة المحاولة
              </button>
            )}
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Quick topics */}
      <div className="flex-shrink-0 px-3 py-2 bg-white border-t border-gray-100 flex gap-2 overflow-x-auto">
        {[
          { text: '📦 تتبع شحنة', q: 'كيف أتابع شحنتي؟' },
          { text: '💰 الأسعار',   q: 'كم سعر الشحن؟' },
          { text: '🗺️ التغطية',  q: 'هل توصلون لأسوان؟' },
          { text: '🔄 الإرجاع',  q: 'كيف أرجع شحنة؟' },
        ].map((item, i) => (
          <button key={i} onClick={() => setInput(item.q)} className="px-3 py-1.5 bg-gray-100 hover:bg-red-50 text-gray-700 hover:text-red-700 text-xs rounded-full whitespace-nowrap border border-gray-200 hover:border-red-200 transition-all flex-shrink-0">
            {item.text}
          </button>
        ))}
      </div>

      {/* Input */}
      <div className="flex-shrink-0 p-3 sm:p-4 bg-white border-t border-gray-200">
        <form onSubmit={handleSubmit} className="flex gap-2 flex-row-reverse">
          <input
            type="text"
            value={input}
            onChange={e => setInput(e.target.value)}
            placeholder="اكتب رسالتك..."
            className="flex-1 min-w-0 px-3 sm:px-4 py-2.5 bg-gray-100 border border-gray-200 rounded-xl text-sm text-right focus:outline-none focus:ring-2 focus:ring-red-400"
          />
          <button type="submit" disabled={!input.trim() || isLoading} className="flex-shrink-0 px-3 sm:px-5 py-2.5 text-white bg-red-600 rounded-xl font-medium disabled:opacity-40 transition-all flex items-center gap-2 hover:opacity-90 active:scale-95">
            <Send className="w-4 h-4" />
            <span className="hidden sm:inline">إرسال</span>
          </button>
        </form>
      </div>
    </div>
  )
}

export function PersistentChat({ apiStatus, lang }: { apiStatus: 'checking' | 'online' | 'offline'; lang: Language }) {
  const [isOpen, setIsOpen] = useState(false)
  const isRtl = lang === 'ar'

  return (
    <div className={`fixed bottom-6 ${isRtl ? 'left-6' : 'right-6'} z-[100]`}>
      <button
        onClick={() => setIsOpen(!isOpen)}
        aria-label={isRtl ? 'المحادثة' : 'Chat'}
        className="w-14 h-14 rounded-full bg-red-600 text-white flex items-center justify-center shadow-lg hover:shadow-red-500/30 hover:scale-105 active:scale-95 transition-all"
      >
        {isOpen ? <X className="w-6 h-6" /> : <MessageCircle className="w-6 h-6" />}
      </button>

      {isOpen && (
        <div className={`absolute bottom-20 ${isRtl ? 'left-0' : 'right-0'} w-[min(350px,calc(100vw-3rem))] shadow-2xl`}>
          <ChatWidget apiStatus={apiStatus} />
        </div>
      )}
    </div>
  )
}
