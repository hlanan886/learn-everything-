'use client'
import React from 'react'
import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'

const QUOTE = "The only true wisdom is in knowing you know nothing."
const QUOTE_ZH = "我唯一知道的，就是我一无所知。"

const SOCRATES_ASCII = `\
⠀⠀⠀⠀⠀⠀⠀⠀⢀⣀⣤⣤⣶⣶⣶⣶⣤⣤⣀⡀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⢀⣤⣶⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣶⣤⡀⠀⠀⠀⠀
⠀⠀⢀⣴⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣦⡀⠀⠀
⠀⣰⣿⣿⣿⣿⣿⣿⣿⠿⠿⠿⠿⠿⠿⠿⠿⠿⢿⣿⣿⣿⣿⣿⣿⣆⠀
⢰⣿⣿⣿⣿⣿⣿⡟⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢻⣿⣿⣿⣿⣿⣿⡆
⣾⣿⣿⣿⣿⣿⣿⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⣿⣿⣿⣿⣿⣿⣷
⣿⣿⣿⣿⣿⣿⡿⠀⠀⠀⢀⣀⣀⣀⣀⣀⣀⡀⠀⠀⢿⣿⣿⣿⣿⣿⣿
⢹⣿⣿⣿⣿⣿⣷⡀⠀⠀⣾⣿⣿⣿⣿⣿⣿⣷⠀⠀⢸⣿⣿⣿⣿⣿⡏
⠈⢿⣿⣿⣿⣿⣿⣧⠀⠀⠘⠛⠛⠛⠛⠛⠛⠛⠁⠀⣼⣿⣿⣿⣿⡿⠁
⠀⠈⢿⣿⣿⣿⣿⣿⣧⡀⠀⠀⠀⠀⠀⠀⠀⠀⢀⣼⣿⣿⣿⣿⡿⠁⠀
⠀⠀⠀⠻⣿⣿⣿⣿⣿⣿⣦⣄⡀⠀⠀⢀⣠⣴⣿⣿⣿⣿⣿⠟⠀⠀⠀
⠀⠀⠀⠀⠈⠻⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⡿⠋⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠈⠙⠻⢿⣿⣿⣿⣿⣿⣿⣿⣿⡿⠛⠉⠀⠀⠀⠀⠀`

export default function LandingPage() {
  const router = useRouter()
  const [showWelcome, setShowWelcome] = useState(false)
  const [typedChars, setTypedChars] = useState(0)
  const [cursor, setCursor] = useState(true)

  // Check localStorage on mount
  useEffect(() => {
    const dismissed = localStorage.getItem('welcome.dismissed')
    if (!dismissed) setShowWelcome(true)
  }, [])

  // Typewriter effect
  useEffect(() => {
    if (!showWelcome && typedChars <= QUOTE.length) {
      const t = setTimeout(() => setTypedChars(c => c + 1), 45)
      return () => clearTimeout(t)
    }
  }, [showWelcome, typedChars])

  // Blinking cursor
  useEffect(() => {
    const t = setInterval(() => setCursor(c => !c), 530)
    return () => clearInterval(t)
  }, [])

  const handleInitialize = () => {
    localStorage.setItem('welcome.dismissed', 'true')
    setShowWelcome(false)
    router.push('/quick-setup?onboarding=true')
  }

  return (
    <div className="min-h-screen flex flex-col lg:flex-row items-center justify-center p-4 lg:p-12 relative">

      {/* Left / Top — ASCII Socrates + vertical terminal lines */}
      <div className="flex-1 flex items-center justify-center w-full max-w-2xl">
        <pre className="text-[6px] lg:text-[7px] leading-[1.05] text-cyan-500/40 font-mono select-none">
          {SOCRATES_ASCII}
        </pre>
      </div>

      {/* Right / Bottom — Quote + Button */}
      <div className="flex-1 flex flex-col items-center justify-center w-full max-w-lg space-y-8 lg:pl-8">

        {/* Title — 横向排布，艺术感光晕 */}
        <h1 className="text-5xl lg:text-7xl font-bold text-white crt-text-white text-center tracking-wider"
            style={{ textShadow: '0 0 40px rgba(6,182,212,0.3), 0 0 80px rgba(6,182,212,0.1)' }}>
          <span className="text-white">学习</span>
          <span className="text-cyan-400 crt-text ml-4">引擎</span>
        </h1>

        {/* Quote with typewriter */}
        <div className="w-full border-t border-b border-cyan-900/40 py-6">
          <p className="text-sm lg:text-base text-cyan-100/90 font-mono leading-relaxed min-h-[4em]">
            &gt; {QUOTE.slice(0, typedChars)}
            {cursor && <span className="text-cyan-400">▊</span>}
          </p>
          {typedChars > QUOTE.length && (
            <p className="text-xs text-gray-600 font-mono mt-2">
              — 苏格拉底，公元前 469 年
            </p>
          )}
        </div>

        {/* Initialize button */}
        <button onClick={handleInitialize}
          className="glow-button px-10 py-4 text-sm lg:text-base tracking-widest uppercase font-mono">
          [ 开始学习 ]
        </button>
      </div>

      {/* ===== WelcomeModal ===== */}
      {showWelcome && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center animate-fade-in-up"
          style={{ background: 'rgba(2, 6, 23, 0.92)', backdropFilter: 'blur(8px)' }}
          onClick={e => { if (e.target === e.currentTarget) handleInitialize() }}>
          <div className="glass-card rounded-none w-full max-w-md mx-4 p-0 border-cyan-800/30"
            onClick={e => e.stopPropagation()}>
            {/* Header */}
            <div className="border-b border-cyan-900/40 px-6 py-4 flex items-center gap-2">
              <span className="text-cyan-400 text-sm font-mono">▸</span>
              <span className="text-cyan-400 text-sm font-mono tracking-wider">WELCOME TO LEARN-EVERYTHING</span>
            </div>
            {/* Content */}
            <div className="px-6 py-6 space-y-4">
              <div className="text-center">
                <div className="text-3xl font-bold text-white crt-text-white mb-2 font-mono tracking-wider">
                  学习引擎
                </div>
                <div className="text-xs text-cyan-700 font-mono">
                  {QUOTE_ZH}
                </div>
              </div>
              <div className="space-y-3">
                {[
                  ['🎯', '设定目标', '告诉我你想学什么，AI 为你拆解成清晰的学习路径'],
                  ['🤖', 'AI 规划', '智能分析前置知识，生成专属于你的学习节奏'],
                  ['🚀', '开始沉浸', '在工作台中逐节攻克，AI 助教随时为你答疑解惑'],
                ].map(([icon, title, desc]) => (
                  <div key={title} className="flex items-start gap-3 p-3" style={{ background: 'rgba(6, 182, 212, 0.03)' }}>
                    <span className="text-lg flex-shrink-0">{icon}</span>
                    <div>
                      <div className="text-sm font-mono text-cyan-300">{title}</div>
                      <div className="text-xs text-gray-500 font-mono mt-0.5">{desc}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
            {/* Button */}
            <div className="border-t border-cyan-900/40 px-6 py-4">
              <button onClick={handleInitialize}
                className="glow-button w-full py-3 text-sm tracking-widest uppercase font-mono">
                [ 开启学习之旅 ]
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
