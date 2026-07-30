'use client'
import React from 'react'

import { useState } from 'react'

const STATUS_ICONS = {
  mastered: '✅',
  learning: '📖',
  skipped: '⏭',
  pending: '🔒',
  weak: '⚠️',
}

const STATUS_COLORS: Record<string, string> = {
  mastered: 'text-emerald-400 bg-emerald-950/30 border-emerald-700/50',
  learning: 'text-cyan-400 bg-cyan-950/30 border-cyan-700/50',
  skipped: 'text-gray-400 bg-gray-950/20 border-gray-700/50',
  pending: 'text-amber-400 bg-amber-950/30 border-amber-700/50',
  weak: 'text-orange-400 bg-orange-950/30 border-orange-700/50',
}

export default function PrereqAccordion({ prerecs }: { prerecs: Array<{ id: number; code: string; title: string; status: string; mastery?: number } | { id: number; code: string; title: string; status: 'pending' | 'mastered' | 'learning' | 'weak' | 'skipped' }> }) {
  const [isOpen, setIsOpen] = useState(false)
  const [expandedPrereq, setExpandedPrereq] = useState<number | null>(null)

  if (!prerecs || prerecs.length === 0) return null

  const masteredCount = prerecs.filter(p => p.status === 'mastered').length
  const totalCount = prerecs.length

  return (
    <div className="mb-4">
      {/* Accordion Header */}
      <button type="button" onClick={() => setIsOpen(!isOpen)}
        className="w-full group transition-all duration-200">
        <div className="border border-cyan-900/40 rounded-xl p-3.5 bg-cyan-950/30 backdrop-blur-sm hover:border-cyan-700/50 hover:bg-cyan-950/40 flex items-center justify-between">
          <div className="flex items-center gap-3 flex-1">
            <span className="text-xs font-mono text-cyan-200 group-hover:text-cyan-400 transition-colors">📌 前置知识 ({totalCount})</span>
            {masteredCount > 0 && (
              <span className="text-xs text-emerald-400 font-mono">✓ {masteredCount}/{totalCount} 已完成</span>
            )}
          </div>
          <svg className={`w-4 h-4 text-gray-600 group-hover:text-cyan-400 transition-colors shrink-0 ${isOpen ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </div>
      </button>

      {/* Expanded Content */}
      {isOpen && (
        <div className="mt-3 border border-cyan-900/30 rounded-xl p-3.5 bg-cyan-950/20 backdrop-blur-sm animate-slide-in">
          {prerecs.map(prereq => (
            <div key={prereq.id} className="mb-2 last:mb-0">
              <button
                onClick={() => setExpandedPrereq(expandedPrereq === prereq.id ? null : prereq.id)}
                className={`w-full flex items-start gap-2.5 p-2.5 rounded-lg border transition-all duration-200 cursor-group ${
                  expandedPrereq === prereq.id ? 'bg-cyan-950/40 border-cyan-700/50' : 'hover:bg-cyan-950/40 border-transparent'
                }`}
              >
                <span className={`text-base flex-shrink-0 mt-0.5 ${STATUS_COLORS[prereq.status] || STATUS_COLORS.pending}`}>
                  {STATUS_ICONS[prereq.status] || '❓'}
                </span>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-xs font-mono text-gray-400">[{prereq.code}]</span>
                    <span className="text-xs font-mono text-gray-300 truncate">{prereq.title}</span>
                  </div>
                  {prereq.mastery !== undefined && (
                    <div className="flex items-center gap-1.5 mt-1">
                      <span className="text-[10px] text-gray-500 font-mono">进度</span>
                      <div className="h-1.5 flex-1 bg-cyan-950/50 rounded-full overflow-hidden border border-cyan-900/30">
                        <div className="h-full rounded-full transition-all duration-500" style={{ width: `${prereq.mastery}%`, background: 'linear-gradient(90deg, #06b6d4, #3b82f6)' }} />
                      </div>
                      <span className="text-[10px] text-cyan-400 font-mono">{Math.round(prereq.mastery)}%</span>
                    </div>
                  )}
                </div>
              </button>

              {/* Detailed View (expanded) */}
              {expandedPrereq === prereq.id && (
                <div className="mt-2 pl-6.5 border-l-2 border-cyan-900/40 pb-2">
                  <p className="text-xs text-gray-500 font-mono mb-1">ID: {prereq.code}</p>
                  <p className="text-xs text-gray-400 font-mono">状态: {STATUS_ICONS[prereq.status]} {prereq.status}</p>
                  {prereq.mastery !== undefined && (
                    <p className="text-xs text-gray-400 font-mono mt-1">掌握进度: {Math.round(prereq.mastery)}%</p>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
