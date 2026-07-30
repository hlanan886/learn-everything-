'use client'
import React from 'react'
import { useState, useMemo } from 'react'
import { Book, Search, X, Check, ChevronDown, ChevronRight, Layers, FileText } from 'lucide-react'

interface Node {
  id: number; code: string; title: string
  stage: 'base' | 'strengthen' | 'sprint'
  status: 'pending' | 'learning' | 'mastered' | 'weak' | 'skipped'
  hasContent: boolean; learnable: boolean
}

const STAGE_META: Record<string, { icon: string; label: string; color: string }> = {
  base: { icon: '🌱', label: '基础阶段', color: 'text-emerald-400' },
  strengthen: { icon: '💪', label: '强化阶段', color: 'text-blue-400' },
  sprint: { icon: '🔥', label: '冲刺阶段', color: 'text-purple-400' },
}

const getStatusIcon = (status: string, node?: Node): string => {
  switch (status) {
    case 'mastered': return '✅'; case 'learning': return '📖'
    case 'skipped': return '⏭'; case 'weak': return '⚠️'
    case 'pending': return node?.learnable ? '🔓' : '🔒'
    default: return '○'
  }
}
const getStatusLabel = (status: string): string => ({
  mastered: '已掌握', learning: '学习中', skipped: '已跳过', weak: '需加强', pending: '待学习'
}[status] || '')
const getStatusColor = (status: string): string => ({
  mastered: 'text-emerald-400 bg-emerald-950/30 border-emerald-700/50',
  learning: 'text-cyan-400 bg-cyan-950/30 border-cyan-700/50',
  skipped: 'text-gray-400 bg-gray-950/20 border-gray-700/50',
  weak: 'text-amber-400 bg-amber-950/30 border-amber-700/50',
  pending: 'text-gray-400 bg-gray-950/20 border-gray-700/50',
}[status] || 'text-gray-400')

// Simulate chapter grouping: every 3 nodes form a chapter within each stage
function buildChapterTree(nodes: Node[]) {
  const stages = nodes.reduce((acc, n) => {
    if (!acc[n.stage]) acc[n.stage] = []
    acc[n.stage].push(n)
    return acc
  }, {} as Record<string, Node[]>)

  return Object.entries(stages).map(([stage, stageNodes]) => {
    const chapters: { title: string; nodes: Node[] }[] = []
    for (let i = 0; i < stageNodes.length; i += 3) {
      const chunk = stageNodes.slice(i, i + 3)
      const startCode = chunk[0].code
      const endCode = chunk[chunk.length - 1].code
      chapters.push({
        title: startCode + ' — ' + endCode,
        nodes: chunk,
      })
    }
    return { stage, chapters }
  })
}

export default function CourseDropdown({ nodes, selectedId, onSelect }: {
  nodes: Node[]; selectedId: string | null; onSelect: (id: string | null) => void
}) {
  const [isOpen, setIsOpen] = useState(false)
  const [filterText, setFilterText] = useState('')
  const [expandedStages, setExpandedStages] = useState<Record<string, boolean>>({})
  const [expandedChapters, setExpandedChapters] = useState<Record<string, boolean>>({})

  const filteredNodes = useMemo(() =>
    nodes.filter(n => (n.title || '').toLowerCase().includes((filterText || '').toLowerCase()) || (n.code || '').toLowerCase().includes((filterText || '').toLowerCase())),
    [nodes, filterText]
  )

  const treeData = useMemo(() => buildChapterTree(filteredNodes), [filteredNodes])

  const toggleStage = (stage: string) =>
    setExpandedStages(prev => ({ ...prev, [stage]: !prev[stage] }))
  const toggleChapter = (key: string) =>
    setExpandedChapters(prev => ({ ...prev, [key]: !prev[key] }))

  if (!nodes.length) return null

  const selectedNode = nodes.find(n => n.id.toString() === selectedId)
  // Auto-expand the stage of the selected node
  if (selectedNode && !expandedStages[selectedNode.stage]) {
    setTimeout(() => setExpandedStages(prev => ({ ...prev, [selectedNode.stage]: true })), 0)
  }

  return (
    <div className="mt-4">
      <label className="block text-xs text-gray-500 font-mono mb-2 tracking-wider flex items-center gap-1">
        <Layers className="w-3 h-3" />
        ▸ 课程导航 ({nodes.length} 节点)
      </label>

      <div className="relative">
        <button onClick={() => setIsOpen(!isOpen)}
          className={'w-full flex items-center justify-between px-3 py-2.5 rounded-lg border text-xs font-mono transition-all duration-200 ' +
            (isOpen ? 'bg-cyan-950/40 border-cyan-600/50' : 'border-cyan-900/40 hover:bg-cyan-950/30 hover:border-cyan-700/50')}>
          <span className={selectedId ? 'text-cyan-300 truncate' : 'text-gray-500'}>
            {selectedNode ? '[' + selectedNode.code + '] ' + selectedNode.title : '选择课程节点'}
          </span>
          <ChevronDown className={'w-3 h-3 text-gray-500 flex-shrink-0 ml-2 transition-transform ' + (isOpen ? 'rotate-180' : '')} />
        </button>

        {isOpen && (
          <div className="absolute z-50 mt-1 w-full border border-cyan-900/40 rounded-lg overflow-hidden backdrop-blur-md" style={{ background: 'rgba(2,6,23,0.95)' }}>
            {/* Search */}
            <div className="px-3 py-2 border-b border-cyan-900/30 bg-cyan-950/20">
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-gray-500 absolute left-2 top-1/2 transform -translate-y-1/2 pointer-events-none" />
                <input type="text" placeholder="搜索课程..." value={filterText}
                  onChange={(e) => setFilterText(e.target.value)}
                  className="w-full pl-7 pr-2 py-1.5 bg-transparent border-none text-xs font-mono text-gray-300 placeholder-gray-500 focus:outline-none focus:ring-1 focus:ring-cyan-500/30" />
                {filterText && (
                  <button onClick={() => setFilterText('')}
                    className="absolute right-2 top-1/2 transform -translate-y-1/2 text-gray-500 hover:text-cyan-400">
                    <X className="w-3 h-3" />
                  </button>
                )}
              </div>
            </div>

            {/* Tree */}
            <div className="max-h-80 overflow-y-auto">
              {filteredNodes.length === 0 ? (
                <div className="py-6 text-center text-xs font-mono text-gray-500">未找到匹配的课程</div>
              ) : (
                treeData.map(({ stage, chapters }) => {
                  const meta = STAGE_META[stage] || { icon: '📌', label: stage, color: 'text-gray-400' }
                  const stageExpanded = expandedStages[stage] !== false
                  const totalCount = chapters.reduce((s, c) => s + c.nodes.length, 0)
                  const doneCount = chapters.reduce((s, c) => s + c.nodes.filter(n => n.status === 'mastered' || n.status === 'learning').length, 0)

                  return (
                    <div key={stage}>
                      {/* Stage header */}
                      <button onClick={() => toggleStage(stage)}
                        className="w-full flex items-center gap-2 px-3 py-2 text-xs font-mono border-b border-cyan-900/30 bg-cyan-950/30 hover:bg-cyan-950/50 transition-colors">
                        {stageExpanded ? <ChevronDown className="w-3 h-3 text-gray-500" /> : <ChevronRight className="w-3 h-3 text-gray-500" />}
                        <span>{meta.icon}</span>
                        <span className={meta.color + ' font-semibold'}>{meta.label}</span>
                        <span className="ml-auto text-xs text-gray-500">{doneCount}/{totalCount}</span>
                      </button>

                      {stageExpanded && chapters.map((chapter, ci) => {
                        const chapterKey = stage + '-' + ci
                        const chExpanded = expandedChapters[chapterKey] !== false

                        return (
                          <div key={chapterKey}>
                            {/* Chapter header */}
                            <button onClick={() => toggleChapter(chapterKey)}
                              className="w-full flex items-center gap-2 pl-8 pr-3 py-1.5 text-xs font-mono border-b border-cyan-900/20 hover:bg-cyan-950/20 transition-colors">
                              {chExpanded ? <ChevronDown className="w-2.5 h-2.5 text-gray-600" /> : <ChevronRight className="w-2.5 h-2.5 text-gray-600" />}
                              <FileText className="w-3 h-3 text-gray-500" />
                              <span className="text-gray-500">章节 {ci + 1}</span>
                              <span className="text-[10px] text-gray-600">{chapter.nodes.length} 节点</span>
                            </button>

                            {chExpanded && chapter.nodes.map(node => {
                              const isSelected = selectedId === node.id.toString()
                              const icon = getStatusIcon(node.status, node)
                              const label = getStatusLabel(node.status)
                              const colorClass = getStatusColor(node.status)

                              return (
                                <button key={node.id}
                                  onClick={() => { onSelect(node.id.toString()); setIsOpen(false) }}
                                  className={'w-full text-left flex items-center gap-2 pl-12 pr-3 py-2 text-xs font-mono transition-all duration-200 ' +
                                    (isSelected ? 'bg-cyan-950/50 border-l-2 border-cyan-400 text-cyan-300' : 'text-gray-400 hover:bg-cyan-950/30 hover:text-gray-200 border-l-2 border-transparent')}>
                                  <span className={'flex-shrink-0 ' + colorClass}>{icon}</span>
                                  <span className="flex-1 truncate">[{node.code}] {node.title}</span>
                                  <span className={'text-[10px] px-1.5 py-0.5 rounded ' + colorClass}>{label}</span>
                                  {isSelected && <Check className="w-3 h-3 text-cyan-400 flex-shrink-0 animate-pulse" />}
                                </button>
                              )
                            })}
                          </div>
                        )
                      })}
                    </div>
                  )
                })
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}