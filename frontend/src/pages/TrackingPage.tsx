import React, { useState } from 'react'
import { Search, CheckCircle2, AlertCircle, Mail, MessageCircle, Package, Truck, XCircle } from 'lucide-react'
import { Translations, Language } from '../translations'
import { API_BASE, C, Page } from '../utils/constants'
import { motion } from 'framer-motion'

interface TrackingPageProps {
  t: Translations
  lang: Language
  initialNumber?: string
  onNavigate: (p: Page) => void
}

interface TrackingResult {
  tracking_number: string
  status: string
  destination: string
  estimated_delivery: string | null
  created_at: string
}

const STATUS_ICONS: Record<string, typeof Package> = {
  delivered: CheckCircle2,
  in_transit: Truck,
  collected: Truck,
  canceled: XCircle,
  cancelled: XCircle,
}

export function TrackingPage({ t, lang, initialNumber, onNavigate }: TrackingPageProps) {
  const [trackingNumber, setTrackingNumber] = useState(initialNumber || '')
  const [contact, setContact] = useState('')
  const [isSearching, setIsSearching] = useState(false)
  const [result, setResult] = useState<TrackingResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const isRtl = lang === 'ar'

  const handleTrack = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setResult(null)
    setIsSearching(true)
    try {
      const res = await fetch(`${API_BASE}/api/tracking`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tracking_number: trackingNumber.trim(), contact: contact.trim() }),
      })
      if (res.ok) setResult(await res.json())
      else if (res.status === 429) setError(t.tracking.tooMany)
      else if (res.status === 404 || res.status === 422) setError(t.tracking.notFound)
      else setError(t.tracking.failed)
    } catch {
      setError(t.tracking.failed)
    } finally {
      setIsSearching(false)
    }
  }

  const formatDate = (value: string | null) =>
    value ? new Date(value).toLocaleDateString(lang === 'ar' ? 'ar-EG' : 'en-GB') : t.tracking.unknown

  const inputClass = `w-full px-5 py-4 bg-gray-50/50 border border-gray-200 rounded-2xl focus:outline-none focus:ring-4 focus:ring-red-500/20 focus:border-red-500/50 text-base font-medium transition-all ${isRtl ? 'pr-12 text-right' : 'pl-12 text-left'}`
  const iconClass = `absolute ${isRtl ? 'right-5' : 'left-5'} top-1/2 -translate-y-1/2 text-gray-400 w-5 h-5`
  const StatusIcon = (result && STATUS_ICONS[result.status]) || Package

  return (
    <div className="pt-24 sm:pt-32 pb-24 min-h-screen bg-[#F8FAFC] relative overflow-hidden">
      <div className="absolute top-0 right-0 w-[500px] h-[500px] bg-red-500/5 rounded-full blur-[100px] pointer-events-none -translate-y-1/2 translate-x-1/3" />
      <div className="absolute bottom-0 left-0 w-[500px] h-[500px] bg-blue-500/5 rounded-full blur-[100px] pointer-events-none translate-y-1/3 -translate-x-1/3" />

      <div className="relative max-w-3xl mx-auto px-4 sm:px-6 z-10">
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, ease: 'easeOut' }}
          className="text-center mb-12"
        >
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-white shadow-xl shadow-red-500/10 mb-6 border border-gray-100">
            <Search className="w-8 h-8 text-red-500" />
          </div>
          <h1 className="text-3xl sm:text-5xl font-extrabold mb-4 tracking-tight" style={{ color: C.secondary }}>{t.tracking.title}</h1>
          <p className="text-gray-500 text-base sm:text-lg max-w-xl mx-auto">{t.tracking.subtitle}</p>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.5, delay: 0.2 }}
          className="bg-white/80 backdrop-blur-xl rounded-[2rem] shadow-2xl shadow-gray-200/50 border border-white p-6 sm:p-10 mb-8"
        >
          <form onSubmit={handleTrack} className="space-y-4">
            <div className="relative">
              <Search className={iconClass} />
              <input type="text" required minLength={4} maxLength={50} value={trackingNumber} onChange={e => setTrackingNumber(e.target.value)}
                aria-label={t.tracking.trackingNumber} placeholder={t.tracking.placeholder} className={inputClass} />
            </div>
            <div className="relative">
              <Mail className={iconClass} />
              <input type="text" required minLength={5} maxLength={120} value={contact} onChange={e => setContact(e.target.value)}
                aria-label={t.tracking.contact} placeholder={t.tracking.contact} className={inputClass} />
            </div>
            <button type="submit" disabled={isSearching}
              className="w-full px-8 py-4 text-white rounded-2xl font-bold disabled:opacity-60 transition-all duration-300 hover:shadow-lg hover:shadow-red-500/30 active:scale-95 flex items-center justify-center gap-2"
              style={{ backgroundColor: C.primary }}>
              {isSearching && <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />}
              <span>{isSearching ? t.tracking.searching : t.tracking.button}</span>
            </button>
          </form>

          {error && (
            <div role="alert" className="mt-6 flex items-center gap-3 p-4 bg-red-50 border border-red-100 rounded-2xl text-red-700 text-sm font-medium">
              <AlertCircle className="w-5 h-5 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {result && (
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="mt-10 pt-10 border-t border-gray-100">
              <div className="flex items-center gap-5 mb-8">
                <div className="w-14 h-14 rounded-2xl flex items-center justify-center flex-shrink-0 text-white"
                  style={{ backgroundColor: result.status === 'delivered' ? C.success : C.secondary }}>
                  <StatusIcon className="w-7 h-7" />
                </div>
                <div className="min-w-0">
                  <p className="font-extrabold text-xl text-gray-900">{t.tracking.statuses[result.status] ?? result.status}</p>
                  <p className="font-mono text-sm text-gray-500" dir="ltr">{result.tracking_number}</p>
                </div>
              </div>
              <dl className="grid sm:grid-cols-3 gap-6">
                {[
                  [t.tracking.destination, result.destination],
                  [t.tracking.created, formatDate(result.created_at)],
                  [t.tracking.estimated, formatDate(result.estimated_delivery)],
                ].map(([label, value]) => (
                  <div key={label}>
                    <dt className="text-sm text-gray-500 font-medium mb-1">{label}</dt>
                    <dd className="font-bold text-gray-900 break-words">{value}</dd>
                  </div>
                ))}
              </dl>
            </motion.div>
          )}
        </motion.div>

        <div className="text-center">
          <p className="text-gray-500 text-sm mb-3 font-medium">{t.tracking.helpText}</p>
          <button onClick={() => onNavigate('support')} className="inline-flex items-center gap-2 text-lg font-extrabold hover:opacity-80 transition-opacity" style={{ color: C.primary }}>
            <MessageCircle className="w-5 h-5" />{t.tracking.askAssistant}
          </button>
        </div>
      </div>
    </div>
  )
}
