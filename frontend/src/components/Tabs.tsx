'use client'
import { usePathname } from 'next/navigation'
import Link from 'next/link'

const TABS = [
  { id: 'quick-setup', label: '⚡ 模型配置', path: '/quick-setup' },
  { id: 'path-generator', label: '🎯 学习路线', path: '/path-generator' },
  { id: 'workbench', label: '📚 学习工作台', path: '/workbench' },
  { id: 'review', label: '🔄 间隔复习', path: '/review' },
  { id: 'quiz', label: '📝 查漏测验', path: '/quiz' },
  { id: 'dashboard', label: '📈 学习看板', path: '/dashboard' },
  { id: 'error-book', label: '❌ 错题本', path: '/error-book' },
]

export default function Tabs() {
  const pathname = usePathname()

  return (
    <nav className="bg-white border-b border-gray-200 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16 overflow-x-auto">
          <div className="flex-shrink-0 text-xl font-bold text-[#4F46E5]">🧠 学习引擎</div>
          <div className="flex space-x-1">
            {TABS.map(tab => (
              <Link
                key={tab.id}
                href={tab.path}
                className={`px-3 py-2 rounded-md text-sm font-medium whitespace-nowrap transition-colors ${
                  pathname === tab.path
                    ? 'bg-[#4F46E5] text-white'
                    : 'text-gray-600 hover:bg-gray-100 hover:text-[#4F46E5]'
                }`}
              >
                {tab.label}
              </Link>
            ))}
          </div>
        </div>
      </div>
    </nav>
  )
}