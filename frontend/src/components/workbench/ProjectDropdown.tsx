'use client'
import React from 'react'

import { useState } from 'react'
import { Folder, ChevronDown, ChevronUp, Book, Plus, Search, X, Check } from 'lucide-react'

type ProjectItem = {
  id: number
  title: string
  topic: string
  progress: number
  status: 'active' | 'paused' | 'completed'
}

export default function ProjectDropdown({ projects, selectedId, onSelect }: {
  projects: ProjectItem[]
  selectedId: number | null
  onSelect: (id: number) => void
}) {
  const [isOpen, setIsOpen] = useState(false)
  const [filterText, setFilterText] = useState('')
  const [expandedProjects, setExpandedProjects] = useState<number[]>([])

  const toggleExpand = (id: number) => {
    setExpandedProjects(prev =>
      prev.includes(id) ? prev.filter(p => p !== id) : [...prev, id]
    )
  }

  const filteredProjects = projects.filter(p =>
    p.title.toLowerCase().includes(filterText.toLowerCase()) ||
    p.topic.toLowerCase().includes(filterText.toLowerCase())
  )

  const getStatusColor = (status: ProjectItem['status']) => {
    switch (status) {
      case 'active': return 'text-emerald-400 bg-emerald-950/30 border-emerald-700/50'
      case 'paused': return 'text-amber-400 bg-amber-950/30 border-amber-700/50'
      case 'completed': return 'text-cyan-400 bg-cyan-950/30 border-cyan-700/50'
      default: return 'text-gray-400'
    }
  }

  const getStatusLabel = (status: ProjectItem['status']) => {
    switch (status) {
      case 'active': return '▶ 进行中'
      case 'paused': return '⏸ 已暂停'
      case 'completed': return '✓ 已完成'
      default: return ''
    }
  }

  return (
    <div className="mb-4">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg border text-xs font-mono transition-all duration-200 ${
          isOpen ? 'bg-cyan-950/40 border-cyan-600/50' : 'border-cyan-900/40 hover:bg-cyan-950/30 hover:border-cyan-700/50'
        }`}
      >
        <div className="flex items-center gap-2">
          <Folder className="w-4 h-4 text-cyan-400" />
          <span className={selectedId ? 'text-cyan-300' : 'text-gray-400'}>
            {selectedId ? '当前项目：' : '选择项目'}
          </span>
        </div>
        <ChevronDown className={`w-3 h-3 text-gray-500 transition-transform ${isOpen ? 'rotate-180' : ''}`} />
      </button>

      {isOpen && (
        <div className="absolute z-50 mt-1 w-full border border-cyan-900/40 rounded-lg overflow-hidden backdrop-blur-md" style={{ background: 'rgba(2,6,23,0.95)' }}>
          {/* Search Bar */}
          <div className="px-3 py-2 border-b border-cyan-900/30 bg-cyan-950/20">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-gray-500 absolute left-2 top-1/2 transform -translate-y-1/2" />
              <input
                type="text"
                placeholder="搜索项目..."
                value={filterText}
                onChange={(e) => setFilterText(e.target.value)}
                className="w-full pl-7 pr-2 py-1.5 bg-transparent border-none text-xs font-mono text-gray-300 placeholder-gray-500 focus:outline-none focus:ring-1 focus:ring-cyan-500/30"
              />
              {filterText && (
                <button
                  onClick={() => { setFilterText(''); setIsOpen(false); }}
                  className="absolute right-2 top-1/2 transform -translate-y-1/2 text-gray-500 hover:text-cyan-400 text-xs"
                >
                  <X className="w-3 h-3" />
                </button>
              )}
            </div>
          </div>

          {/* Projects List */}
          <div className="max-h-64 overflow-y-auto">
            {filteredProjects.length === 0 ? (
              <div className="py-6 text-center text-xs font-mono text-gray-500">
                暂无匹配的项目
              </div>
            ) : (
              filteredProjects.map(project => (
                <div
                  key={project.id}
                  onClick={() => {
                    onSelect(project.id)
                    setIsOpen(false)
                  }}
                  className={`px-3 py-2.5 cursor-pointer transition-all duration-200 flex items-start gap-2.5 ${
                    selectedId === project.id
                      ? 'bg-cyan-950/50 border border-cyan-700/50 text-cyan-300'
                      : 'hover:bg-cyan-950/30 text-gray-400'
                  }`}
                >
                  <Book className="w-4 h-4 flex-shrink-0 mt-0.5 opacity-70" />
                  <div className="flex-1 min-w-0">
                    <div className="font-mono text-xs font-medium truncate">{project.title}</div>
                    <div className="text-[10px] text-gray-500 font-mono mt-0.5">{project.topic}</div>
                  </div>
                  <div className="flex flex-col items-end gap-1">
                    <span className={`text-[10px] px-1.5 py-0.5 rounded ${getStatusColor(project.status)}`}>{getStatusLabel(project.status)}</span>
                    {project.progress > 0 && (
                      <div className="w-12 h-1 bg-cyan-950/50 rounded overflow-hidden">
                        <div className="h-full bg-gradient-to-r from-cyan-500 to-blue-500 transition-all duration-500" style={{ width: `${project.progress}%` }}></div>
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>

          {/* Add New Button */}
          <div className="px-3 py-2 border-t border-cyan-900/30 bg-cyan-950/20">
            <button className="w-full flex items-center justify-center gap-2 py-2 text-xs font-mono text-cyan-400 hover:bg-cyan-950/30 rounded-lg transition-colors">
              <Plus className="w-3.5 h-3.5" /> 添加新项目
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
