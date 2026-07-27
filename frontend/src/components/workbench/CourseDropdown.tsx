'use client'
import { useState } from 'react'

interface Node {
  id: number
  code: string
  title: string
  stage: string
  status: string
  hasContent: boolean
  learnable: boolean
}

interface CourseDropdownProps {
  nodes: Node[]
  selectedId: string | null
  onSelect: (id: string | null) => void
}

const STAGE_ICONS = {
  base: '🌱 基础',
  strengthen: '💪 强化',
  sprint: '🔥 冲刺',
}

export default function CourseDropdown({
  nodes,
  selectedId,
  onSelect,
}: CourseDropdownProps) {
  const [isOpen, setIsOpen] = useState(false)

  if (nodes.length === 0) {
    return (
      <div className="mt-4">
        <label className="block text-sm font-medium text-gray-700 mb-2">课程</label>
        <select
          disabled
          className="w-full p-2 border border-gray-300 rounded-md bg-gray-100"
        >
          <option value="">请选择课程</option>
        </select>
      </div>
    )
  }

  // Group nodes by stage
  const grouped: Record<string, Node[]> = {}
  nodes.forEach(node => {
    if (!grouped[node.stage]) grouped[node.stage] = []
    grouped[node.stage].push(node)
  })

  return (
    <div className="mt-4">
      <label className="block text-sm font-medium text-gray-700 mb-2">课程（按阶段分组）</label>
      <div className="relative">
        <button
          type="button"
          onClick={() => setIsOpen(!isOpen)}
          className="w-full flex items-center justify-between p-2 border border-gray-300 rounded-md bg-white hover:bg-gray-50 transition-text"
        >
          <span>
            {selectedId !== null
              ? nodes.find(n => n.id.toString() === selectedId)?.title
              : '请选择课程'}
          </span>
          <svg
            className="w-4 h-4 ml-2 text-gray-500"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </button>

        {isOpen && (
          <div className="absolute z-10 w-full mt-1 bg-white border border-gray-300 rounded-md shadow-lg max-h-96 overflow-y-auto">
            {Object.entries(grouped).map(([stage, stageNodes]) => (
              <div key={stage}>
                {/* Stage header */}
                <div className="px-4 py-2 text-xs font-semibold text-gray-500 border-b border-gray-100">
                  {STAGE_ICONS[stage] || stage}
                </div>
                {/* Nodes in this stage */}
                {stageNodes.map(node => {
                  const isSelected = selectedId === node.id.toString()
                  const icon = node.status === 'mastered' ? '✅' :
                             node.status === 'learning' ? '📖' :
                             node.status === 'skipped' ? '⏭' :
                             node.learnable ? '🔓' : '🔒'
                  const contentMark = node.hasContent ? '📝' : '⏳'
                  return (
                    <button
                      key={node.id}
                      type="button"
                      onClick={() => {
                        onSelect(node.id.toString())
                        setIsOpen(false)
                      }}
                      className={`w-full text-left px-4 py-2 text-sm ${
        isSelected
          ? 'bg-blue-50 text-blue-700'
          : 'hover:bg-gray-50 text-gray-700'
      `}
                    >
                      {icon}{contentMark} [{node.code}] {node.title}
                    </button>
                  )
                })}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}