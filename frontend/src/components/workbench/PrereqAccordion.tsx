'use client'
import { useState } from 'react'

interface PrereqNode {
  id: number
  code: string
  title: string
  status: string
}

interface PrereqAccordionProps {
  prerecs: PrereqNode[]
}

export default function PrereqAccordion({ prerecs }: PrereqAccordionProps) {
  const [isOpen, setIsOpen] = useState(false)
  const statusIcons: Record<string, string> = {
    mastered: '✅',
    learning: '📖',
    skipped: '⏭',
    pending: '🔒',
    weak: '⚠️',
  }

  const masteredCount = prerecs.filter(p => p.status === 'mastered').length

  if (prerecs.length === 0) {
    return null // No prerequisites to show
  }

  return (
    <div className="mb-4">
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between p-3 bg-white rounded-lg border border-gray-200 hover:bg-gray-50 transition-colors text-left"
      >
        <span className="font-semibold text-gray-700 flex items-center">
          📌 前置知识 ({prerecs.length})
        </span>
        <svg
          className={`w-4 h-4 text-gray-500 transform transition-transform ${
            isOpen ? 'rotate-180' : ''
          }`}
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {isOpen && (
        <div className="mt-2 bg-gray-50 rounded-lg border border-gray-200 p-4">
          {masteredCount > 0 && (
            <div className="text-sm font-medium text-gray-700 mb-3">
              已完成 {masteredCount}/{prerecs.length}
            </div>
          )}
          <ul className="space-y-2">
            {prerecs.map(prereq => (
              <li
                key={prereq.id}
                className="flex items-start space-x-2 p-2 bg-white rounded-sm border border-gray-100"
              >
                <span className="text-lg flex-shrink-0">
                  {statusIcons[prereq.status] || '❓'}
                </span>
                <span className="text-sm">
                  <strong>[{prereq.code}]</strong> {prereq.title}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}