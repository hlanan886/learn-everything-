'use client'
import React from 'react'

import { useState } from 'react'
import { ChevronLeft, ChevronRight, RefreshCw, List } from 'lucide-react'

const STATUS_LABELS: Record<string, string> = {
  learning: '🚀 开始学习',
  mastered: '✅ 已掌握',
  skipped: '⏭ 跳过',
  pending: '📖 待学',
}

const STATUS_COLORS: Record<string, string> = {
  learning: 'text-cyan-400 bg-cyan-950/30 border-cyan-700/50',
  mastered: 'text-emerald-400 bg-emerald-950/30 border-emerald-700/50',
  skipped: 'text-gray-400 bg-gray-950/20 border-gray-700/50',
  pending: 'text-amber-400 bg-amber-950/30 border-amber-700/50',
}

export default function ActionButtons({ nodeId, status, onUpdateStatus }: {
  nodeId: number
  status: string
  onUpdateStatus: (s: string) => void
}) {
  const [isOpen, setIsOpen] = useState(false)
  const [isConfirmDelete, setConfirmDelete] = useState(false)
  const [selectedStatus, setSelectedStatus] = useState(status)

  const label = STATUS_LABELS[status] || STATUS_LABELS.pending
  const colorClass = STATUS_COLORS[status] || STATUS_COLORS.pending

  const handleStatusChange = (newStatus: string) => {
    setSelectedStatus(newStatus)
    onUpdateStatus(newStatus)
    setIsOpen(false)
  }

  const handleConfirmDelete = () => {
    // Mock delete action - will be replaced with real API call
    console.log('Deleting node:', nodeId)
    setConfirmDelete(false)
    // After deletion, show confirmation toast or redirect to next node
  }

  return (
    <div className="mt-6 space-y-4">
      {/* Status Selector */}
      <div className="relative">
        <button type="button" onClick={() => setIsOpen(!isOpen)}
          className={`w-full flex items-center justify-between px-4 py-3 rounded-lg border text-xs font-mono transition-all duration-200 ${
            STATUS_COLORS[status] || STATUS_COLORS.pending
          } group`}
        >
          <div className="flex items-center gap-2">
            <span className="text-gray-400">当前状态</span>
            <span className="font-medium">{label}</span>
          </div>
          <svg className="w-4 h-4 text-gray-500 group-hover:text-cyan-400 transition-colors shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </button>

        {/* Dropdown Menu */}
        {isOpen && (
          <div className="absolute z-40 w-full mt-1 border border-cyan-900/40 rounded-lg overflow-hidden backdrop-blur-md" style={{ background: 'rgba(2,6,23,0.95)' }}>
            <div className="space-y-1">
              {['learning', 'mastered', 'skipped'].map(s => (
                <button
                  key={s}
                  onClick={() => handleStatusChange(s)}
                  className={`w-full px-4 py-2.5 text-left text-xs font-mono transition-all duration-200 ${
                    s === status ? 'bg-cyan-950/50 text-cyan-300 border border-cyan-700/50' : 'text-gray-400 hover:bg-cyan-950/30 hover:text-cyan-300'
                  }`}
                >
                  {STATUS_LABELS[s]}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Action Buttons Grid - Two rows */}
      <div className="grid grid-cols-2 gap-3">
        {/* Row 1 */}
        <button
          onClick={() => window.location.href = `/quiz?nodeId=${nodeId}`}
          className="group relative overflow-hidden py-3 rounded-lg border border-cyan-700/30 text-cyan-400 text-xs font-mono text-center transition-all duration-200 hover:bg-cyan-950/30 hover:border-cyan-600/50 hover:shadow-[0_0_20px_rgba(6,182,212,0.3)]"
        >
          <span className="relative z-10">🧪 专项测验</span>
          <div className="absolute inset-0 bg-gradient-to-r from-transparent via-cyan-500/20 to-transparent translate-x-full group:hover:translate-x-0 transition-transform duration-700" />
        </button>

        <button
          onClick={() => onUpdateStatus('mastered')}
          className="group relative overflow-hidden py-3 rounded-lg border border-emerald-700/30 text-emerald-400 text-xs font-mono text-center transition-all duration-200 hover:bg-emerald-950/30 hover:border-emerald-600/50 hover:shadow-[0_0_20px rgba(16,185,129,0.3)]"
        >
          <span className="relative z-10">✅ 标记掌握</span>
          <div className="absolute inset-0 bg-gradient-to-r from-transparent via-emerald-500/20 to-transparent translate-x-full group:hover:translate-x-0 transition-transform duration-700" />
        </button>

        {/* Row 2 */}
        <button
          className="group relative overflow-hidden py-3 rounded-lg border border-cyan-900/40 text-gray-500 text-xs font-mono text-center transition-all duration-200 hover:bg-cyan-950/30 hover:text-gray-300 hover:border-cyan-700/50"
        >
          <span className="relative z-10 flex items-center justify-center gap-1">
            <ChevronLeft className="w-3.5 h-3.5" /> 上节
          </span>
        </button>

        <button
          className="group relative overflow-hidden py-3 rounded-lg border border-cyan-900/40 text-gray-500 text-xs font-mono text-center transition-all duration-200 hover:bg-cyan-950/30 hover:text-gray-300 hover:border-cyan-700/50"
        >
          <span className="relative z-10 flex items-center justify-center gap-1">
            下节 <ChevronRight className="w-3.5 h-3.5" />
          </span>
        </button>
      </div>

      {/* Secondary Actions Row */}
      <div className="flex gap-2">
        <button
          onClick={() => setSelectedStatus('learning')}
          className="flex-1 py-2 rounded-lg border border-cyan-900/40 text-xs font-mono text-gray-500 hover:bg-cyan-950/30 hover:text-cyan-300 transition-all duration-200"
        >
          🔄 重新标记学习
        </button>

        <button
          onClick={() => setConfirmDelete(true)}
          className="flex-1 py-2 rounded-lg border border-red-900/40 text-red-500 text-xs font-mono hover:bg-red-950/30 hover:text-red-300 transition-all duration-200 relative overflow-hidden"
        >
          <span className="relative z-10">🗑️ 删除节点</span>
        </button>
      </div>

      {/* Delete Confirmation Modal */}
      {isConfirmDelete && (
        <div className="fixed inset-0 z-[50] flex items-center justify-center" style={{ background: 'rgba(2,6,23,0.8)', backdropFilter: 'blur(4px)' }}>
          <div className="glass-card rounded-xl p-6 max-w-sm mx-4 border-red-900/40" style={{ background: 'rgba(2,6,23,0.95)' }}>
            <div className="flex items-start gap-3 mb-3">
              <span className="text-2xl">⚠️</span>
              <div>
                <h3 className="text-sm font-semibold text-red-400 font-mono">确认删除</h3>
                <p className="text-xs text-gray-400 font-mono mt-1">此操作不可恢复，确定要删除该学习节点吗？</p>
              </div>
            </div>
            <div className="flex gap-2 pt-2">
              <button
                onClick={() => setConfirmDelete(false)}
                className="flex-1 py-2 rounded-lg border border-cyan-900/40 text-gray-500 text-xs font-mono hover:bg-cyan-950/30"
              >
                取消
              </button>
              <button
                onClick={handleConfirmDelete}
                className="flex-1 py-2 rounded-lg border border-red-700/50 text-red-400 text-xs font-mono hover:bg-red-950/30 hover:text-red-300"
              >
                确认删除
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
