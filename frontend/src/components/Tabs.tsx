'use client'
import React from 'react'
import { usePathname } from 'next/navigation'
import Link from 'next/link'

const TABS = [
  { id: 'quick-setup', label: '⚡ 模型配置', path: '/quick-setup' },
  { id: 'path-generator', label: '🎯 学习路线', path: '/path-generator' },
  { id: 'workbench', label: '📚 学习工作台', path: '/workbench' },
  { id: 'review', label: '🔄 间隔复习', path: '/review' },
  { id: 'quiz-test', label: '📝 查漏补缺', path: '/quiz-test' },
  { id: 'resource-library', label: '📁 资料库', path: '/resource-library' },
  { id: 'dashboard', label: '📊 学习看板', path: '/dashboard' },
]

export default function Tabs() {
  const pathname = usePathname() ?? ''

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
        </div>
      </div>
    </nav>
  )
}