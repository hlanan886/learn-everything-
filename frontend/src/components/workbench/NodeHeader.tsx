'use client'
import React from 'react'

import { useState } from 'react'

const STATUS_LABELS: Record<string, string> = {
  pending: '⏳ 待学',
  learning: '📖 学习中',
  mastered: '✅ 已掌握',
  skipped: '⏭ 跳过',
  weak: '⚠️ 薄弱',
}

const STATUS_COLORS: Record<string, string> = {
  mastering: 'text-emerald-400 bg-emerald-950/30 border-emerald-700/50',
  learning: 'text-cyan-400 bg-cyan-950/30 border-cyan-700/50',
  pending: 'text-gray-400 bg-gray-950/20 border-cyan-900/40',
  mastered: 'text-emerald-400 bg-emerald-950/30 border-emerald-700/50',
  skipped: 'text-gray-400 bg-gray-950/20 border-gray-700/50',
  weak: 'text-amber-400 bg-amber-950/30 border-amber-700/50',
}

export default function NodeHeader({ node }: { node: { id: number; code: string; title: string; status: string; difficulty: number; estHours: number; mastery?: number } }) {
  const [isOpen, setIsOpen] = useState(false)
  const label = STATUS_LABELS[node.status] || node.status
  const colorClass = STATUS_COLORS[node.status] || STATUS_COLORS.pending
  const progress = node.mastery || Math.random() * 30 // mock mastery

  return (
    <div className="mb-4">
      <button type="button" onClick={() => setIsOpen(!isOpen)}
        className="w-full group transition-all duration-200">
        <div className="border border-cyan-900/40 rounded-xl p-4.5 bg-cyan-950/30 backdrop-blur-sm hover:border-cyan-700/50 hover:bg-cyan-950/40">
          <div className="flex items-start justify-between">
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-3 mb-2">
                <span className="text-xs font-mono text-gray-500">[{node.code}]</span>
                <h2 className="text-base font-semibold text-cyan-100 font-mono truncate">{node.title}</h2>
              </div>

              {/* Progress Bar */}
              <div className="mb-3">
                <div className="flex justify-between text-xs font-mono mb-1">
                  <span className={colorClass}>掌握进度</span>
                  <span className={colorClass}>{Math.round(progress)}%</span>
                </div>
                <div className="h-2 bg-cyan-950/50 rounded-[2px] overflow-hidden border border-cyan-900/30">
                  <div
                    className="h-full rounded-[2px] transition-all duration-500"
                    style={{ width: `${progress}%`, background: `linear-gradient(90deg, #06b6d4, #3b82f6)` }}
                  />
                </div>
              </div>

              {/* Meta Info */}
              <div className="flex items-center gap-4 flex-wrap">
                <span className={`px-2 py-1 rounded font-mono text-xs ${colorClass}`}>{label}</span>
                <span className="text-xs text-gray-400 font-mono">
                  ⭐ {node.difficulty}/5 · 🕐 {node.estHours}小时
                </span>
              </div>
            </div>

            <svg className={`w-5 h-5 text-gray-600 group-hover:text-cyan-400 transition-colors shrink-0 ${isOpen ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
            </svg>
          </div>
        </div>
      </button>

      {isOpen && (
        <div className="mt-3 p-4.5 border border-cyan-900/30 rounded-xl bg-cyan-950/20 backdrop-blur-sm animate-slide-in">
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="text-xs text-gray-500 font-mono block mb-1">节点ID</span>
              <span className="text-cyan-100 font-mono text-xs">{node.id.toString()}</span>
            </div>
            <div>
              <span className="text-xs text-gray-500 font-mono block mb-1">预估时长</span>
              <span className="text-cyan-100 font-mono text-xs">{node.estHours} 小时</span>
            </div>
            <div>
              <span className="text-xs text-gray-500 font-mono block mb-1">难度等级</span>
              <span className="text-cyan-100 font-mono text-xs">
                {'⭐'.repeat(node.difficulty)}{' '.repeat(5 - node.difficulty)}
              </span>
            </div>
            <div>
              <span className="text-xs text-gray-500 font-mono block mb-1">当前状态</span>
              <span className="text-cyan-100 font-mono text-xs">{label}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
