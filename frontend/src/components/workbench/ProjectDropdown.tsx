'use client'
import { useState } from 'react'

interface Project {
  id: number
  title: string
}

interface ProjectDropdownProps {
  projects: Project[]
  selectedId: number | null
  onSelect: (id: number | null) => void
}

export default function ProjectDropdown({
  projects,
  selectedId,
  onSelect,
}: ProjectDropdownProps) {
  const [isOpen, setIsOpen] = useState(false)

  if (!projects || projects.length === 0) {
    return (
      <div className="mb-4">
        <label className="block text-sm font-medium text-gray-700 mb-2">项目</label>
        <select
          disabled
          className="w-full p-2 border border-gray-300 rounded-md bg-gray-100"
        >
          <option value="">请选择项目</option>
        </select>
      </div>
    )
  }

  return (
    <div className="mb-4">
      <label className="block text-sm font-medium text-gray-700 mb-2">项目</label>
      <div className="relative">
        <button
          type="button"
          onClick={() => setIsOpen(!isOpen)}
          className="w-full flex items-center justify-between p-2 border border-gray-300 rounded-md bg-white hover:bg-gray-50 transition-colors"
        >
          <span>
            {selectedId !== null
              ? projects.find(p => p.id === selectedId)?.title
              : '请选择项目'}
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
          <div className="absolute z-10 w-full mt-1 bg-white border border-gray-300 rounded-md shadow-lg max-h-60 overflow-y-auto">
            {projects.map(project => (
              <button
                key={project.id}
                type="button"
                onClick={() => {
                  onSelect(project.id)
                  setIsOpen(false)
                }}
                className={`w-full text-left px-4 py-2 text-sm ${
                  selectedId === project.id
                    ? 'bg-blue-50 text-blue-700'
                    : 'hover:bg-gray-50'
                }`}
              >
                #{project.id} {project.title}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}