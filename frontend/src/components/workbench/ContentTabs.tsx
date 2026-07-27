'use client'
import { useState } from 'react'

interface Resource {
  id: number
  title: string
  url?: string
  rtype: string
  description?: string
}

interface ContentTabsProps {
  activeTab: 'practice' | 'note' | 'resource'
  onTabChange: (tab: 'practice' | 'note' | 'resource') => void
  node: any
  practice: string
  note: string
  resources: Resource[]
  onSaveNote: (content: string) => void
}

export default function ContentTabs({
  activeTab,
  onTabChange,
  node,
  practice,
  note,
  resources,
  onSaveNote,
}: ContentTabsProps) {
  return (
    <div className="bg-white rounded-lg border border-gray-200 shadow-sm mb-4">
      {/* Tab navigation */}
      <div className="flex border-b border-gray-200">
        <button
          onClick={() => onTabChange('practice')}
          className={`flex-1 py-3 px-4 font-medium transition-colors ${
            activeTab === 'practice'
              ? 'bg-blue-50 text-blue-600 border-b-2 border-blue-500'
              : 'text-gray-600 hover:bg-gray-50'
          }`}
        >
          🧪 实操课程
        </button>
        <button
          onClick={() => onTabChange('note')}
          className={`flex-1 py-3 px-4 font-medium transition-colors ${
            activeTab === 'note'
              ? 'bg-blue-50 text-blue-600 border-b-2 border-blue-500'
              : 'text-gray-600 hover:bg-gray-50'
          }`}
        >
          📝 我的笔记
        </button>
        <button
          onClick={() => onTabChange('resource')}
          className={`flex-1 py-3 px-4 font-medium transition-colors ${
            activeTab === 'resource'
              ? 'bg-blue-50 text-blue-600 border-b-2 border-blue-500'
              : 'text-gray-600 hover:bg-gray-50'
          }`}
        >
          📚 参考资料
        </button>
      </div>

      {/* Tab content */}
      <div className="p-4 min-h-[200px]">
        {activeTab === 'practice' && (
          <div>
            <h3 className="text-sm font-semibold text-gray-700 mb-2">实操课程</h3>
            {practice ? (
              <div className="prose prose-sm max-w-none bg-gray-50 rounded p-4">
                {practice}
              </div>
            ) : (
              <p className="text-gray-500 italic">本节暂无实操课程。</p>
            )}
          </div>
        )}

        {activeTab === 'note' && (
          <div>
            <h3 className="text-sm font-semibold text-gray-700 mb-2">我的笔记</h3>
            <textarea
              value={note}
              onChange={(e) => { /* TODO: implement note editing */ }}
              className="w-full h-32 p-3 border border-gray-300 rounded-md resize-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              placeholder="记录理解、疑问、总结..."
            />
            <div className="mt-2 flex justify-end">
              <button
                onClick={() => onSaveNote(note)}
                className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors text-sm"
              >
                💾 保存笔记
              </button>
            </div>
          </div>
        )}

        {activeTab === 'resource' && (
          <div>
            <h3 className="text-sm font-semibold text-gray-700 mb-2">参考资料</h3>
            {resources.length > 0 ? (
              <div className="space-y-3">
                {resources.map(res => (
                  <div key={res.id} className="border border-gray-200 rounded-lg p-3 bg-gray-50">
                    <div className="font-medium text-gray-800">{res.title}</div>
                    <div className="text-xs text-gray-600 mt-1">
                      类型: {res.rtype.toUpperCase()}
                      {res.url && ` | 来源: ${res.url}`}
                    </div>
                    {res.description && (
                      <div className="text-sm text-gray-700 mt-2">{res.description}</div>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-gray-500 italic">暂无可展示参考资料。</p>
            )}
          </div>
        )}
      </div>
    </div>
  )
}