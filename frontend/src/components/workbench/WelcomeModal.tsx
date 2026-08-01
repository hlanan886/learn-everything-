'use client'
import React from 'react'

import { useEffect, useRef, useState } from 'react'

interface WelcomeModalProps {
  onClose: () => void
}

const STEPS = [
  {
    icon: '🎯',
    title: '设定目标',
    desc: '输入你想学的内容，AI 帮你规划专属学习路径',
  },
  {
    icon: '🤖',
    title: 'AI 规划',
    desc: '智能分析前置知识，生成个性化的学习节奏和进度',
  },
  {
    icon: '🚀',
    title: '开始学习',
    desc: '在工作台逐节攻克，AI 助教随时为你答疑解惑',
  },
]

export default function WelcomeModal({ onClose }: WelcomeModalProps) {
  const [exiting, setExiting] = useState(false)
  const [mounted, setMounted] = useState(false)
  const primaryButtonRef = useRef<HTMLButtonElement>(null)
  const hasFocusedRef = useRef(false)

  // Check localStorage - if already dismissed, close immediately
  useEffect(() => {
    const dismissed = localStorage.getItem('welcome.dismissed')
    if (dismissed === 'true') {
      onClose()
      return
    }
    setMounted(true)
  }, [onClose])

  // Focus on primary button for keyboard navigation
  useEffect(() => {
    if (mounted && primaryButtonRef.current && !hasFocusedRef.current) {
      requestAnimationFrame(() => {
        try {
          primaryButtonRef.current?.focus()
        } catch { /* silent fail */ }
        hasFocusedRef.current = true
      })
    }
  }, [mounted])

  const handleDismiss = () => {
    localStorage.setItem('welcome.dismissed', 'true')
    setExiting(true)
    setTimeout(() => onClose(), 300)
  }

  // Handle overlay click
  const handleOverlayClick = (e: React.MouseEvent) => {
    if (e.target === e.currentTarget && !exiting) {
      handleDismiss()
    }
  }

  // ESC key to close
  useEffect(() => {
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && !exiting) {
        handleDismiss()
      }
    }
    if (mounted) {
      window.addEventListener('keydown', handleEsc)
    }
    return () => window.removeEventListener('keydown', handleEsc)
  }, [mounted, exiting])

  if (!mounted) return null

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="welcome-title"
      className={`fixed inset-0 z-[60] flex items-center justify-center p-4 ${
        exiting ? 'opacity-0 pointer-events-none' : ''
      }`}
      style={{
        background: 'rgba(2, 6, 23, 0.9)',
        backdropFilter: 'blur(8px)',
      }}
      onClick={handleOverlayClick}
    >
      <div
        className={`glass-card rounded-none w-full max-w-md mx-4 p-0 overflow-hidden border-cyan-800/30 ${
          exiting ? '' : 'animate-fade-in-up'
        }`}
        onClick={e => e.stopPropagation()}
      >
        {/* Header Section */}
        <div className="px-8 py-10 text-center bg-gradient-to-b from-cyan-950/50 to-transparent">
          <div className="text-5xl mb-4 animate-pulse-slow">🧠</div>
          <h1
            id="welcome-title"
            className="text-2xl font-bold text-white tracking-wider font-mono mb-2"
            style={{ textShadow: '0 0 20px rgba(6,182,212,0.5)' }}
          >
            欢迎来到<br/>学习引擎
          </h1>
          <p className="text-xs text-gray-400 font-mono">把学习变成可执行的流水线</p>
        </div>

        {/* Steps List */}
        <div className="px-8 py-6 space-y-3">
          {STEPS.map((step, idx) => (
            <div
              key={step.title}
              className={`flex items-start gap-3 p-3.5 rounded-lg border transition-all duration-300 ${
                idx === 0
                  ? 'border-cyan-700/50 bg-cyan-950/30 hover:border-cyan-600/50 hover:bg-cyan-950/40'
                  : 'border-cyan-900/30 bg-cyan-950/20 hover:border-cyan-800/40 hover:bg-cyan-950/30'
              }`}
              style={{ animationDelay: `${idx * 100}ms` }}
            >
              <span className="text-xl flex-shrink-0 mt-0.5">{step.icon}</span>
              <div className="flex-1 min-w-0">
                <div className="text-sm font-medium text-white font-mono">{step.title}</div>
                <div className="text-xs text-gray-400 font-mono mt-1 leading-relaxed">{step.desc}</div>
              </div>
            </div>
          ))}
        </div>

        {/* Action Button */}
        <div className="px-8 pb-8 pt-6 border-t border-cyan-900/30 bg-cyan-950/20">
          <button
            ref={primaryButtonRef}
            type="button"
            onClick={handleDismiss}
            className="w-full py-3.5 px-6 bg-gradient-to-r from-cyan-600 to-blue-600 text-white font-mono text-sm tracking-widest uppercase rounded-lg transition-all duration-200 hover:from-cyan-500 hover:to-blue-500 hover:shadow-[0_0_20px_rgba(6,182,212,0.4)] focus:outline-none focus:ring-2 focus:ring-cyan-400/50"
          >
            🚀 开启学习之旅
          </button>
          <p className="text-xs text-gray-500 font-mono mt-3 text-center opacity-60">点击即表示同意开始使用学习引擎</p>
        </div>
      </div>
    </div>
  )
}

// Add critical CSS animations
const style = `
@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

@keyframes slideIn {
  from { opacity: 0; transform: translateY(-20px); }
  to { opacity: 1; transform: translateY(0); }
}

@keyframes scaleIn {
  from { opacity: 0; transform: scale(0.95); }
  to { opacity: 1; transform: scale(1); }
}

@keyframes slideDown {
  from { opacity: 0; transform: translateY(-10px); }
  to { opacity: 1; transform: translateY(0); }
}

@keyframes pulseSlow {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.6; }
}

.animate-pulse-slow {
  animation: pulseSlow 3s ease-in-out infinite;
}

.animate-fade-in-up {
  animation: slideIn 0.4s cubic-bezier(0.16, 1, 0.3, 1);
}

/* For workbench modal */
.glass-card {
  background: rgba(2, 6, 23, 0.65);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
}
`

if (typeof window !== 'undefined') {
  const head = document.head
  let styleEl = head.querySelector<HTMLStyleElement>('style[data-workbench-welcome]')
  if (!styleEl) {
    styleEl = document.createElement('style')
    styleEl.dataset.workbenchWelcome = 'true'
    head.appendChild(styleEl)
  }
  styleEl.textContent = style
}
