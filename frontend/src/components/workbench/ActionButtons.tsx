'use client'
import { useState } from 'react'

interface ActionButtonsProps {
  nodeId: number
  status: string
  onUpdateStatus: (status: string) => void
  onRegenerate: () => void
  onAudit: () => void
  onNext: () => void
  onPrev: () => void
}

const ACTION_BUTTONS = {
  learning: { label: '🚀 学习中', variant: 'secondary', action: 'learning' },
  mastered: { label: '✅ 已掌握', variant: 'primary', action: 'mastered' },
  skipped: { label: '⏭ 跳过', variant: 'secondary', action: 'skipped' },
  pending: { label: '📖 开始学习', variant: 'secondary', action: 'learning' },
}

export default function ActionButtons({
  nodeId,
  status,
  onUpdateStatus,
  onRegenerate,
  onAudit,
  onNext,
  onPrev,
}: ActionButtonsProps) {
  const [showStatusMenu, setShowStatusMenu] = useState(false)
  const currentAction = ACTION_BUTTONS[status] || ACTION_BUTTONS.pending

  const handleUpdateStatus = (newStatus: string) => {
    onUpdateStatus(newStatus)
    setShowStatusMenu(false)
  }

  return (
    <div className="mt-6 bg-white rounded-lg border border-gray-200 p-4">
      {/* Status selector dropdown */}
      <div className="mb-4 relative">
        <button
          type="button"
          onClick={() => setShowStatusMenu(!showStatusMenu)}
          className={`w-full flex items-center justify-between px-4 py-2 rounded-md border ${
            status === 'mastered'
              ? 'bg-green-50 border-green-200 text-green-700'
              : status === 'learning'
              ? 'bg-blue-50 border-blue-200 text-blue-700'
              : status === 'skipped'
              ? 'bg-gray-50 border-gray-200 text-gray-700'
              : 'bg-white border-gray-300 text-gray-700 hover:bg-gray-50'
          }`}
        >
          <span>当前状态</span>
          <span>{currentAction.label}</span>
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </button>

        {showStatusMenu && (
          <div className="absolute z-10 w-full mt-1 bg-white border border-gray-300 rounded-md shadow-lg">
            <button
              onClick={() => handleUpdateStatus('learning')}
              className="w-full px-4 py-2 text-left text-sm hover:bg-gray-100 transition-colors"
            >
              📖 学习中
            </button>
            <button
              onClick={() => handleUpdateStatus('mastered')}
              className="w-full px-4 py-2 text-left text-sm hover:bg-gray-100 transition-colors"
            >
              ✅ 已掌握
            </button>
            <button
              onClick={() => handleUpdateStatus('skipped')}
              className="w-full px-4 py-2 text-left text-sm hover:bg-gray-100 transition-colors"
            >
              ⏭ 跳过
            </button>
          </div>
        )}
      </div>

      {/* Action buttons row */}
      <div className="flex gap-2">
        <button
          onClick={onPrev}
          className="flex-1 px-3 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors text-sm font-medium"
        >
          ← 上节
        </button>
        <button
          onClick={onRegenerate}
          className="px-3 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors text-sm font-medium"
        >
          🔄 重生成
        </button>
        <button
          onClick={onAudit}
          className="px-3 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors text-sm font-medium"
        >
          🧭 审计
        </button>
        <button
          onClick={onNext}
          className="flex-1 px-3 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors text-sm font-medium"
        >
          下节 →
        </button>
      </div>
    </div>
  )
}