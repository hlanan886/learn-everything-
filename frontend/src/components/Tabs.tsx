'use client'
import React from 'react'
import { usePathname } from 'next/navigation'
import Link from 'next/link'
import { useLlmConfig } from '@/lib/llm-config'

const TABS = [
  { id: 'quick-setup', label: '⚡ 配置模型', path: '/quick-setup' },
  { id: 'path-generator', label: '🎯 学习路线规划', path: '/path-generator' },
  { id: 'workbench', label: '📚 学习工作台', path: '/workbench' },
  { id: 'quiz-test', label: '📝 温故测验', path: '/quiz-test' },
  { id: 'resource-library', label: '📁 资料库', path: '/resource-library' },
  { id: 'dashboard', label: '📊 学习看板', path: '/dashboard' },
]

export default function Tabs() {
  const pathname = usePathname() ?? ''
  const { config, isConfigured, clearConfig } = useLlmConfig()

  return (
    <nav className="sticky top-0 z-50 border-b border-cyan-900/40"
      style={{ background: 'rgba(2, 6, 23, 0.85)', backdropFilter: 'blur(12px)' }}>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center h-14 overflow-x-auto">
          <Link href="/" className="flex-shrink-0 mr-6 flex items-center gap-2 hover:opacity-80 transition-opacity">
            <span className="text-cyan-400 text-lg font-bold crt-text">Learn-everything</span>
            <span className="text-xs text-cyan-700 font-mono">v0.1.0</span>
          </Link>
          <div className="w-px h-6 bg-cyan-900/40 mr-4" />
          <div className="flex space-x-1">
            {TABS.map(tab => {
              const isActive = pathname === tab.path
              return (
                <Link key={tab.id} href={tab.path}
                  className={'px-3 py-1.5 rounded text-sm font-mono whitespace-nowrap transition-all duration-200 ' + (isActive ? 'text-cyan-400 bg-cyan-950/50 crt-text' : 'text-gray-500 hover:text-cyan-400 hover:bg-cyan-950/20')}>
                  {tab.label}
                </Link>
              )
            })}
          </div>

          {/* LLM 配置状态胶囊 */}
          <div className="ml-auto flex items-center flex-shrink-0 pl-4">
            {config.status === 'saving' ? (
              <span className="text-xs font-mono text-cyan-500 flex items-center gap-1.5">
                <span className="w-3 h-3 rounded-full border-2 border-cyan-500 border-t-transparent animate-spin" />
                同步中
              </span>
            ) : isConfigured ? (
              <span className="text-xs font-mono text-emerald-400 flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-emerald-400" />
                已配置 API Key
                <button
                  onClick={() => clearConfig()}
                  className="text-red-400 hover:text-red-300 border border-red-500/30 px-1.5 py-0.5 rounded text-[10px]"
                  title="清除 API Key"
                >
                  清除
                </button>
              </span>
            ) : (
              <Link href="/quick-setup" className="text-xs font-mono text-gray-500 hover:text-cyan-400 flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-gray-500" />
                未配置
              </Link>
            )}
          </div>
        </div>
      </div>
    </nav>
  )
}