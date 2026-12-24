import React from 'react'
import { Translations, Language } from '../translations'
import { C } from '../utils/constants'
import { motion } from 'framer-motion'

export function AboutPage({ t }: { t: Translations; lang: Language }) {
  const containerVariants = {
    hidden: { opacity: 0 },
    show: { opacity: 1, transition: { staggerChildren: 0.1 } }
  }

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    show: { opacity: 1, y: 0, transition: { type: "spring", stiffness: 300, damping: 24 } }
  }

  return (
    <div className="pt-24 sm:pt-32 pb-24 min-h-screen bg-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        
        {/* Header Section */}
        <div className="text-center mb-16 sm:mb-24 relative">
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-64 h-64 bg-red-500/10 rounded-full blur-[80px] pointer-events-none" />
          <motion.h1 
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-4xl sm:text-5xl lg:text-6xl font-extrabold mb-6 tracking-tight relative z-10" style={{ color: C.secondary }}>
            {t.about.title}
          </motion.h1>
          <motion.p 
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.1 }}
            className="text-gray-500 text-lg sm:text-xl max-w-3xl mx-auto leading-relaxed relative z-10">
            {t.about.subtitle}
          </motion.p>
        </div>

        {/* Story Section */}
        <motion.div 
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-100px" }}
          className="bg-gray-50 rounded-[3rem] p-8 sm:p-14 lg:p-20 mb-24 border border-gray-100 shadow-xl shadow-gray-200/50"
        >
          <div className="max-w-4xl mx-auto space-y-6 text-gray-600 leading-loose text-base sm:text-lg font-medium">
            <p>{t.about.p1}</p>
            <p>{t.about.p2}</p>
            <p>{t.about.p3}</p>
          </div>
        </motion.div>

        {/* Stats Grid */}
        <motion.div 
          variants={containerVariants}
          initial="hidden"
          whileInView="show"
          viewport={{ once: true }}
          className="grid grid-cols-2 md:grid-cols-4 gap-6 sm:gap-8 mb-24"
        >
          {t.about.stats.map((s, i) => (
            <motion.div variants={itemVariants} key={i} className="text-center p-8 rounded-[2rem] bg-white border border-gray-100 shadow-lg hover:shadow-xl transition-shadow group relative overflow-hidden">
              <div className="absolute inset-0 bg-red-500/5 translate-y-full group-hover:translate-y-0 transition-transform duration-500" />
              <div className="relative z-10">
                <div className="text-4xl sm:text-5xl font-extrabold mb-3 bg-clip-text text-transparent bg-gradient-to-br from-red-500 to-red-700">{s.number}</div>
                <div className="text-gray-600 font-bold tracking-wide uppercase text-xs sm:text-sm">{s.label}</div>
              </div>
            </motion.div>
          ))}
        </motion.div>
      </div>
    </div>
  )
}
