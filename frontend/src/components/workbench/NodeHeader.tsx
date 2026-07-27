'use client'
import { useState } from 'react'

interface Node {
  id: number
  code: string
  title: string
  status: string
  difficulty: number
  est_hours: number
}

interface NodeHeaderProps {
  node: Node
}

const STATUS_LABELS: Record<string, string> = {
  pending: '⏳待学',
  learning: '📖学习中',
  mastered: '✅已掌握',
  skipped: '⏭跳过',
  weak: '⚠️薄弱',
}

export default function NodeHeader({ node }: NodeHeaderProps) {
  const [isOpen, setIsOpen] = useState(false)
  const statusLabel = STATUS_LABELS[node.status] || node.status

  return (
    <div className="mb-4">
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="w-full bg-white rounded-lg shadow-sm border border-gray-200 p-4 hover:border-blue-300 transition-colors"
      >
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <h2 className="text-lg font-bold text-gray-800 mb-1">
              [{node.code}] {node.title}
            </h2>
            <div className="flex flex-wrap gap-2 items-center text-sm">
              <span
                className={`px-2 py-1 rounded-full font-semibold ${
                  node.status === 'mastered'
                    ? 'bg-green-100 text-green-700'
                    : node.status === 'learning'
                    ? 'bg-blue-100 text-blue-700'
                    : node.status === 'skipped'
                    ? 'bg-gray-100 text-gray-700'
                    : 'bg-orange-100 text-orange-700'
                }`}
              >
                {statusLabel}
              </span>
              <span className="text-gray-600">
                难度 {node.difficulty}/5 · 预估 {node.est_hours}h
              </span>
            </div>
          </div>
          <svg
            className={`w-5 h-5 text-gray-400 transform transition-transform ${
              isOpen ? 'rotate-180' : ''
            }`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </div>
      </button>

      {isOpen && (
        <div className="mt-2 p-3 bg-gray-50 rounded border border-gray-200 text-sm text-gray-600">
          点击查看更多信息或执行操作
        </div>
      )}
    </div>
  )
}