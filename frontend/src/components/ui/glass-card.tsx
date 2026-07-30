"use client"
import React from 'react'

import { ReactNode, FC } from "react"
import { motion } from "framer-motion"

interface GlassCardProps {
  children: ReactNode
  className?: string
  noPadding?: boolean
}

const GlassCard: FC<GlassCardProps> = ({ children, className = "", noPadding = false }) => {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.6, ease: [0.2, 0, 0, 1] }}
      className={`bg-cyan-950/30 backdrop-blur-md border border-cyan-900/40 rounded-xl ${noPadding ? "" : "p-6"} transition-all duration-300 hover:border-cyan-700/50 ${className}`}
    >
      {children}
    </motion.div>
  )
}

export default GlassCard
