import React, { useState, useEffect } from 'react'
import { translations, Language } from './translations'
import { Page, API_BASE } from './utils/constants'
import { Toast } from './components/common/Toast'
import { PersistentChat } from './components/ChatWidget'
import { Navbar } from './components/layout/Navbar'
import { Footer } from './components/layout/Footer'

import { HomePage } from './pages/HomePage'
import { TrackingPage } from './pages/TrackingPage'
import { ServicesPage } from './pages/ServicesPage'
import { AboutPage } from './pages/AboutPage'
import { ContactPage } from './pages/ContactPage'
import { SupportPage } from './pages/SupportPage'
import { DashboardPage } from './pages/DashboardPage'
import { AdminDashboard } from './pages/AdminDashboard'
import { AuthPanel } from './components/auth/AuthPanel'

export default function App() {
  const [currentPage, setCurrentPage] = useState<Page>('home')
  const [apiStatus, setApiStatus] = useState<'checking' | 'online' | 'offline'>('checking')
  const [trackingNumber, setTrackingNumber] = useState('')
  const [lang, setLang] = useState<Language>('ar')
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' } | null>(null)
  const [isAuthOpen, setIsAuthOpen] = useState(false)
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(!!localStorage.getItem('token'))
  const [isAdmin, setIsAdmin] = useState<boolean>(localStorage.getItem('role') === 'admin')

  const t = translations[lang as keyof typeof translations]
  const isRtl = lang === 'ar'

  useEffect(() => {
    checkApiStatus()
    const interval = setInterval(checkApiStatus, 30000)
    return () => clearInterval(interval)
  }, [])

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'instant' as ScrollBehavior })
  }, [currentPage])

  // Pages that need an account send everyone else home.
  useEffect(() => {
    if (currentPage === 'dashboard' && !isAuthenticated) {
      setIsAuthOpen(true)
      setCurrentPage('home')
    } else if (currentPage === 'admin' && !isAdmin) {
      setCurrentPage('home')
    }
  }, [currentPage, isAuthenticated, isAdmin])

  useEffect(() => {
    const titles: Record<Page, string> = {
      home: 'شحني - Shiphny Express | الشحن السريع في مصر',
      tracking: 'تتبع الشحنة | شحني',
      services: 'الخدمات | شحني',
      about: 'عن الشركة | شحني',
      contact: 'تواصل معنا | شحني',
      support: 'الدعم الفني | شحني',
      dashboard: 'لوحة التحكم | شحني',
      admin: 'لوحة الإدارة | شحني',
    }
    document.title = titles[currentPage]
  }, [currentPage])

  const checkApiStatus = async () => {
    try {
      const r = await fetch(`${API_BASE}/api/health`)
      setApiStatus(r.ok ? 'online' : 'offline')
    } catch { setApiStatus('offline') }
  }

  const logout = () => {
    ;['token', 'role', 'user_id', 'full_name'].forEach(key => localStorage.removeItem(key))
    setIsAuthenticated(false)
    setIsAdmin(false)
    setCurrentPage('home')
  }

  const handleSessionExpired = () => {
    logout()
    setToast({ message: lang === 'ar' ? 'انتهت الجلسة. سجّل الدخول مرة أخرى.' : 'Your session has expired. Please sign in again.', type: 'error' })
    setIsAuthOpen(true)
  }

  const toggleLang = () => setLang((prev: Language) => prev === 'ar' ? 'en' : 'ar')

  return (
    <div className="min-h-screen bg-white selection:bg-red-500/30 selection:text-red-900" dir={isRtl ? 'rtl' : 'ltr'}>
      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}
      
      <Navbar 
        currentPage={currentPage}
        setCurrentPage={setCurrentPage}
        lang={lang}
        toggleLang={toggleLang}
        t={t}
        onOpenAuth={() => setIsAuthOpen(true)}
        isAuthenticated={isAuthenticated}
        isAdmin={isAdmin}
        onLogout={logout}
      />

      <main className="min-h-[calc(100vh-100px)]">
        {currentPage === 'home'     && <HomePage     t={t} lang={lang} isAuthenticated={isAuthenticated} onNavigate={setCurrentPage} trackingNumber={trackingNumber} setTrackingNumber={setTrackingNumber} onOpenAuth={() => setIsAuthOpen(true)} />}
        {currentPage === 'tracking' && <TrackingPage t={t} lang={lang} initialNumber={trackingNumber} onNavigate={setCurrentPage} />}
        {currentPage === 'services' && <ServicesPage t={t} lang={lang} isAuthenticated={isAuthenticated} onOpenAuth={() => setIsAuthOpen(true)} onNavigate={setCurrentPage} />}
        {currentPage === 'about'    && <AboutPage    t={t} lang={lang} />}
        {currentPage === 'contact'  && <ContactPage  t={t} lang={lang} onToast={setToast} />}
        {currentPage === 'support'  && <SupportPage  t={t} apiStatus={apiStatus} />}
        {/* Customer dashboard: only accessible when authenticated */}
        {currentPage === 'dashboard' && isAuthenticated && <DashboardPage lang={lang} onSessionExpired={handleSessionExpired} />}
        {/* Admin dashboard: only accessible when authenticated as admin */}
        {currentPage === 'admin' && isAdmin && <AdminDashboard lang={lang} onSessionExpired={handleSessionExpired} />}

      </main>

      <AuthPanel 
        isOpen={isAuthOpen} 
        onClose={() => setIsAuthOpen(false)} 
        t={t} 
        lang={lang} 
        onToast={setToast} 
        onLoginSuccess={(role) => {
          setIsAuthenticated(true);
          if (role === 'admin') {
            setIsAdmin(true);
            localStorage.setItem('role', 'admin');
            setCurrentPage('admin');
          } else {
            setIsAdmin(false);
            localStorage.setItem('role', 'customer');
            setCurrentPage('dashboard');
          }
        }}
      />

      <Footer t={t} lang={lang} onNavigate={setCurrentPage} />
      
      <PersistentChat apiStatus={apiStatus} lang={lang} />
    </div>
  )
}
