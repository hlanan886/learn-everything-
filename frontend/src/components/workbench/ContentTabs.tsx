'use client'
import React from 'react'

import { useState, useEffect, useCallback } from 'react'
import { Save, PlusCircle, MinusCircle, ExternalLink } from 'lucide-react'

type ResourceType = 'article' | 'video' | 'tool' | 'doc' | 'other'

const RESOURCE_ICONS: Record<ResourceType, string> = {
  article: '📄',
  video: '🎬',
  tool: '🔧',
  doc: '📋',
  other: '📎',
}

const RESOURCE_LABELS: Record<ResourceType, string> = {
  article: '文章',
  video: '视频',
  tool: '工具',
  doc: '文档',
  other: '其他',
}

type TabType = 'practice' | 'note' | 'resource'

interface ResourceItem {
  id: number
  title: string
  url?: string
  rtype: ResourceType
  description?: string
  tags?: string[]
}

export default function ContentTabs({
  activeTab,
  onTabChange,
  practice,
  note,
  resources,
  onSaveNote,
}: {
  activeTab: TabType
  onTabChange: (tab: TabType) => void
  practice: string
  note: string
  resources: ResourceItem[]
  onSaveNote: (content: string) => void
}) {
  const [localNote, setLocalNote] = useState(note)
  const [isAutoSaving, setIsAutoSaving] = useState(false)
  const [savedCount, setSavedCount] = useState(0)

  // Auto-save every 30 seconds
  useEffect(() => {
    const timer = setInterval(() => {
      onSaveNote(localNote)
      setSavedCount(prev => prev + 1)
      setIsAutoSaving(true)
      setTimeout(() => setIsAutoSaving(false), 800)
    }, 30000)

    return () => clearInterval(timer)
  }, [localNote, onSaveNote])

  const handleSave = useCallback(() => {
    onSaveNote(localNote)
    setSavedCount(prev => prev + 1)
  }, [onSaveNote, localNote])

  const tabLabels: Record<TabType, string> = {
    practice: '🧪 实操课程',
    note: '✍️ 笔记记录',
    resource: '📚 参考资料',
  }

  return (
    <div className="border border-cyan-900/40 rounded-xl bg-cyan-950/30 backdrop-blur-sm overflow-hidden">
      {/* Tabs Navigation */}
      <div className="flex border-b border-cyan-900/30 bg-cyan-950/20">
        {(['practice', 'note', 'resource'] as TabType[]).map(tab => (
          <button
            key={tab}
            onClick={() => onTabChange(tab)}
            className={`flex-1 py-3 px-4 text-xs font-mono transition-all duration-200 relative ${
              activeTab === tab
                ? 'text-cyan-400 bg-cyan-950/40'
                : 'text-gray-500 hover:text-cyan-300 hover:bg-cyan-950/30'
            }`}
          >
            {tabLabels[tab]}
            {activeTab === tab && (
              <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-cyan-400 animate-pulse" />
            )}
          </button>
        ))}
      </div>

      {/* Tab Content Area */}
      <div className="min-h-[280px] p-4.5">
        {/* Practice Tab */}
        {activeTab === 'practice' && (
          <div className="space-y-4">
            {practice ? (
              <div className="prose prose-invert max-w-none">
                <h3 className="text-sm font-semibold text-cyan-200 mb-3 flex items-center gap-2">
                  <PlusCircle className="w-4 h-4 text-cyan-400" />
                  实操练习内容
                </h3>
                <div
                  className="bg-cyan-950/40 border border-cyan-900/40 rounded-lg p-4 text-sm leading-relaxed font-mono text-gray-200 whitespace-pre-wrap"
                  style={{ lineHeight: '1.8' }}
                >
                  {practice}
                </div>
              </div>
            ) : (
              <div className="text-center py-8">
                <div className="text-4xl mb-3 opacity-40">🧪</div>
                <p className="text-sm text-gray-500 font-mono italic">暂无实操内容，将在学习过程中生成</p>
              </div>
            )}

            {/* Quick Action Buttons */}
            <div className="flex gap-2 pt-4 border-t border-cyan-900/30">
              <button className="flex-1 py-2 rounded-lg border border-cyan-900/40 text-xs font-mono text-gray-400 hover:bg-cyan-950/30 hover:text-cyan-300 transition-colors">
                📖 标记重点
              </button>
              <button className="flex-1 py-2 rounded-lg border border-cyan-900/40 text-xs font-mono text-gray-400 hover:bg-cyan-950/30 hover:text-cyan-300 transition-colors">
                💾 保存进度
              </button>
            </div>
          </div>
        )}

        {/* Note Tab */}
        {activeTab === 'note' && (
          <div className="space-y-3">
            <div className="relative">
              <textarea
                value={localNote}
                onChange={(e) => setLocalNote(e.target.value)}
                className="w-full h-48 px-4 py-3 border border-cyan-900/40 rounded-lg bg-cyan-950/30 text-gray-200 text-sm font-mono placeholder-gray-600 resize-none focus:outline-none focus:border-cyan-600 focus:ring-1 focus:ring-cyan-500/30 leading-relaxed"
                placeholder="记录你的理解、疑问、总结...（自动每30秒保存一次）"
                rows={8}
              />

              {/* Save Status Indicator */}
              <div className="absolute top-3 right-3 flex items-center gap-1.5 text-xs font-mono">
                {isAutoSaving && (
                  <>
                    <span className="text-emerald-400">✓ 已保存</span>
                    <span className="text-gray-600">·</span>
                  </>
                )}
                <span className={`text-gray-500 ${savedCount > 0 ? 'text-emerald-400' : ''}`}>
                  {savedCount > 0 ? `已保存 ${savedCount} 次` : '未保存'}
                </span>
              </div>
            </div>

            <div className="flex justify-between items-center">
              <div className="flex gap-2">
                <button
                  onClick={handleSave}
                  className={`flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-mono transition-all ${
                    localNote.trim().length > 0
                      ? 'bg-cyan-950/40 border-cyan-700/50 text-cyan-300 hover:bg-cyan-950/50 hover:text-cyan-200'
                      : 'border border-cyan-900/40 text-gray-600 cursor-not-allowed opacity-50'
                  }`}
                >
                  <Save className="w-3.5 h-3.5" /> 手动保存
                </button>
                <button className="px-4 py-2 rounded-lg border border-cyan-900/40 text-xs font-mono text-gray-500 hover:bg-cyan-950/30 hover:text-gray-300 transition-all">
                  🔄 撤销
                </button>
              </div>

              {/* Word Count */}
              <div className="text-xs font-mono text-gray-500">
                {localNote.trim().length} 字
              </div>
            </div>
          </div>
        )}

        {/* Resource Tab */}
        {activeTab === 'resource' && (
          <div className="space-y-3">
            {resources.length > 0 ? (
              <div className="grid grid-cols-1 gap-3">
                {resources.map(resource => (
                  <div
                    key={resource.id}
                    className="border border-cyan-900/30 rounded-lg p-3.5 bg-cyan-950/20 hover:border-cyan-700/50 transition-all duration-200 group"
                  >
                    <div className="flex items-start gap-3">
                      <div className="text-2xl flex-shrink-0">{RESOURCE_ICONS[resource.rtype || 'other']}</div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1.5">
                          <span className="text-xs font-mono text-cyan-300 truncate">{resource.title}</span>
                          <a
                            href={resource.url || '#'}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="ml-auto p-1 rounded hover:bg-cyan-950/40 transition-colors opacity-0 group-hover:opacity-100"
                          >
                            <ExternalLink className="w-3.5 h-3.5 text-cyan-400" />
                          </a>
                        </div>

                        <div className="flex items-center gap-1.5 mb-1.5 flex-wrap">
                          <span className="text-[10px] px-1.5 py-0.5 rounded bg-cyan-950/40 border border-cyan-700/30 text-cyan-400 font-mono">
                            {RESOURCE_LABELS[resource.rtype || 'other']}
                          </span>
                          {resource.url && (
                            <span className="text-[10px] text-gray-500 font-mono">
                              🔗 {resource.url.substring(0, 40)}{resource.url.length > 40 ? '...' : ''}
                            </span>
                          )}
                        </div>

                        {resource.description && (
                          <p className="text-xs text-gray-400 font-mono line-clamp-2 leading-relaxed">
                            {resource.description}
                          </p>
                        )}

                        {resource.tags && resource.tags.length > 0 && (
                          <div className="mt-2 flex gap-1">
                            {resource.tags.slice(0, 3).map((tag, i) => (
                              <span
                                key={i}
                                className="text-[9px] px-1.5 py-0.5 bg-gray-800/50 border border-gray-700/30 rounded text-gray-400 font-mono"
                              >
                                #{tag}
                              </span>
                            ))}
                            {resource.tags.length > 3 && (
                              <span className="text-[9px] text-gray-500 font-mono">+{resource.tags.length - 3}</span>
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 border-dashed border-cyan-900/30 rounded-lg">
                <div className="text-4xl mb-3 opacity-40">📁</div>
                <p className="text-xs text-gray-500 font-mono">暂无参考资料</p>
                <p className="text-xs text-gray-600 font-mono mt-1">可在后端配置或上传相关资料</p>
              </div>
            )}

            {/* Add Resource Button */}
            <button className="w-full py-2.5 border border-dashed border-cyan-900/40 rounded-lg text-xs font-mono text-gray-500 hover:bg-cyan-950/30 hover:text-cyan-400 hover:border-cyan-700/50 transition-all flex items-center justify-center gap-2">
              <PlusCircle className="w-3.5 h-3.5" /> 添加参考资料
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
