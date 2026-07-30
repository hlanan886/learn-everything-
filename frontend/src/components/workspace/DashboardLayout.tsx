'use client'
import React from 'react'

import { useState, useEffect } from 'react'
import {
  ChevronDown, ChevronRight, MenuIcon, XIcon, SettingsIcon, GitBranchIcon,
  FolderIcon, FileTextIcon, MessageSquareIcon, PlusIcon, MinusIcon, ScrollTextIcon, UserIcon, BookOpenIcon,
} from 'lucide-react'
import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import Button from '@/components/ui/button'

// ==================== 类型定义 ====================
type Project = {
  id: number
  title: string
  topic: string
  progress: { total: number; done: number; pct: number }
}

type CourseNode = {
  id: string
  title: string
  description?: string
  children?: CourseNode[]
  status: 'pending' | 'learning' | 'mastered' | 'weak'
  icon?: string
}

type TabKey = 'content' | 'practice' | 'notes' | 'resources'

// ==================== Mock 数据 ====================
const MOCK_PROJECTS: Project[] = [
  { id: 1, title: '人工智能入门', topic: 'AI基础', progress: { total: 20, done: 5, pct: 25 } },
  { id: 2, title: 'Python编程进阶', topic: 'Python开发', progress: { total: 15, done: 8, pct: 53 } },
  { id: 3, title: 'Web前端开发', topic: 'React', progress: { total: 30, done: 12, pct: 40 } },
]

const MOCK_COURSES: CourseNode[] = [
  {
    id: '1', title: '基础知识', status: 'learning', icon: '📘',
    children: [
      { id: '1-1', title: '机器学习导论', status: 'mastered', icon: '📖' },
      { id: '1-2', title: '线性代数基础', status: 'learning', icon: '📊' },
      { id: '1-3', title: '概率统计', status: 'pending', icon: '🎯' },
    ]
  },
  {
    id: '2', title: '深度学习', status: 'pending', icon: '🧠',
    children: [
      { id: '2-1', title: '神经网络原理', status: 'weak', icon: '⚡' },
      { id: '2-2', title: 'CNN图像识别', status: 'pending', icon: '🖼️' },
    ]
  },
  { id: '3', title: '实践项目', status: 'learning', icon: '💻', children: [] },
]

const TAB_LABELS: Record<TabKey, string> = {
  content: '教学内容',
  practice: '实操练习',
  notes: '学习笔记',
  resources: '学习资料',
}

// ==================== 左侧 Sidebar（终端风格）====================
const Sidebar = ({
  selectedProject,
  setSelectedProject,
  courses,
  expandedNodes,
  toggleExpand,
  className,
}: {
  selectedProject: Project | null
  setSelectedProject: (p: Project | null) => void
  courses: CourseNode[]
  expandedNodes: Set<string>
  toggleExpand: (id: string) => void
  className?: string
}) => {
  return (
    <aside className={`sidebar-terminal w-64 flex flex-col h-full overflow-hidden ${className || ''}`}>
      {/* 顶部：项目切换 */}
      <div className="p-3 border-b border-border/20">
        <select
          value={selectedProject?.title || ''}
          onChange={(e) => {
            const val = e.target.value
            const project = MOCK_PROJECTS.find(p => p.title === val) || null
            setSelectedProject(project)
          }}
          className="h-8 px-2 bg-secondary/50 border border-primary/30 text-xs font-mono text-primary w-full cursor-pointer focus:outline-none focus:border-primary"
        >
          <option value="">选择项目</option>
          {MOCK_PROJECTS.map((p) => (
            <option key={p.id} value={p.title}>
              {p.title}
            </option>
          ))}
        </select>
      </div>

      {/* 中部：课程树状视图 */}
      <div className="flex-1 overflow-y-auto p-2 space-y-1">
        {courses.map((course) => (
          <div key={course.id} className="space-y-0">
            <button
              onClick={() => toggleExpand(course.id)}
              className={`w-full flex items-center justify-between px-2 py-1.5 rounded text-xs font-medium transition-colors duration-200 ${
                expandedNodes.has(course.id)
                  ? 'bg-primary/10 text-accent'
                  : 'hover:bg-secondary/40 text-muted hover:text-foreground'
              }`}
            >
              <div className="flex items-center gap-1.5">
                {course.icon && <span className="text-sm">{course.icon}</span>}
                <span>{course.title}</span>
              </div>
              {course.children && course.children.length > 0 && (
                <div className={`transition-transform duration-200 transform ${
                  expandedNodes.has(course.id) ? '' : ''
                }`}>
                  {expandedNodes.has(course.id) ? (
                    <ChevronDown className="w-3 h-3 text-accent" />
                  ) : (
                    <ChevronRight className="w-3 h-3 text-muted" />
                  )}
                </div>
              )}
            </button>

            {/* 展开子节点 */}
            {expandedNodes.has(course.id) && course.children && course.children.length > 0 && (
              <div className="ml-4 space-y-0.5 pl-2 border-l border-border/20">
                {course.children.map((sub) => (
                  <div
                    key={sub.id}
                    className={`flex items-start gap-1.5 px-2 py-1.5 rounded text-xs cursor-pointer transition-colors duration-200 ${
                      sub.status === 'mastered' ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30' :
                      sub.status === 'learning' ? 'bg-blue-500/10 text-blue-400 border border-blue-500/30' :
                      sub.status === 'weak' ? 'bg-amber-500/10 text-amber-400 border border-amber-500/30' :
                      'hover:bg-secondary/40 text-muted hover:text-foreground'
                    }`}
                  >
                    <span className="flex-shrink-0">{sub.icon || '•'}</span>
                    <span className="flex-1">{sub.title}</span>
                    <span className={`text-[10px] px-1 py-0.5 rounded ${
                      sub.status === 'mastered' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' :
                      sub.status === 'learning' ? 'bg-blue-500/20 text-blue-400 border border-blue-500/30' :
                      sub.status === 'weak' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30' : ''
                    }`}>
                      {sub.status === 'mastered' ? '✓' : sub.status === 'learning' ? '⏳' : sub.status === 'weak' ? '!' : '○'}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>

      {/* 底部：设置入口 */}
      <div className="p-3 border-t border-border/20">
        <Button variant="outline" size="md" className="w-full justify-start gap-2 text-xs font-mono text-muted hover:text-accent hover:bg-primary/10">
          <SettingsIcon className="w-3 h-3" />
          <span>系统设置</span>
        </Button>
      </div>
    </aside>
  )
}

// ==================== 右侧 AI 助教（终端风格）====================
const AIGuidance = () => {
  return (
    <aside className="fixed right-4 top-24 w-80 bg-card/95 backdrop-blur-sm border border-primary/30 shadow-lg flex flex-col z-40 max-h-[calc(100vh-8rem)] overflow-hidden rounded-[2px] border-l-[1px]">
      {/* Header */}
      <div className="px-3 py-2.5 border-b border-border/20 bg-secondary/20 sticky top-0 flex items-center gap-2">
        <div className="w-6 h-6 rounded border border-primary/30 flex items-center justify-center bg-primary/10">
          <span className="text-xs">🤖</span>
        </div>
        <div className="flex-1">
          <div className="font-medium text-xs text-accent">AI 学习助手</div>
          <div className="text-[10px] text-muted/70 flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
            在线
          </div>
        </div>
        <Button variant="outline" size="md" className="p-1.5 text-muted hover:text-accent">
          <UserIcon className="w-3 h-3" />
        </Button>
      </div>

      {/* 消息区域 */}
      <div className="flex-1 overflow-y-auto px-3 py-2.5 space-y-2 scroll-smooth">
        <div className="flex items-start gap-2 group">
          <div className="w-6 h-6 rounded border border-primary/30 flex-shrink-0 flex items-center justify-center text-xs mt-0.5 bg-primary/10">
            AI
          </div>
          <div className="msg-bubble ai flex-1 text-xs leading-relaxed">
            你好！我是你的 AI 学习助手。有什么我可以帮你的吗？比如：解释概念、生成练习题、总结笔记等。
          </div>
        </div>
      </div>

      {/* 输入区 */}
      <div className="p-3 border-t border-border/20 bg-secondary/10 relative">
        <input
          type="text"
          placeholder="提问或请求帮助..."
          className="w-full text-xs pr-8 h-7 px-2 py-1.5 bg-secondary/40 border border-border/40 rounded-[2px] focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary/30"
        />
        <div className="absolute bottom-1 right-1 flex gap-1">
          <Button variant="outline" className="p-1 text-muted hover:text-accent border border-border/20">
            <PlusIcon className="w-3 h-3" />
          </Button>
          <Button variant="outline" className="p-1 border-accent/30 text-accent hover:bg-accent/10 text-xs">
            🗑️
          </Button>
        </div>
      </div>
    </aside>
  )
}

// ==================== 主内容区（终端风格）====================
const MainContent = ({
  selectedProject,
  tabKey,
  setTabKey,
}: {
  selectedProject: Project | null
  tabKey: TabKey
  setTabKey: (k: TabKey) => void
}) => {
  if (!selectedProject) {
    return (
      <main className="flex-1 flex items-center justify-center bg-card/20">
        <div className="text-center space-y-4">
          <div className="text-5xl mb-4">📚</div>
          <h2 className="text-base font-semibold text-foreground">请选择一个项目开始学习</h2>
          <p className="text-xs text-muted">从左侧侧边栏选择你感兴趣的学习项目</p>
        </div>
      </main>
    )
  }

  return (
    <main className="flex-1 flex flex-col min-h-0 bg-card/20">
      {/* Header Section — Terminal Style */}
      <div className="px-4 py-3 border-b border-border/20 bg-secondary/30 flex items-start gap-4">
        {/* Breadcrumb */}
        <div className="flex items-center gap-1.5 text-[10px] text-muted/80 font-mono flex-1">
          <span>{selectedProject.topic}</span>
          <span className="mx-1 border-l border-border/30 pl-1.5">/</span>
          <span className="text-accent font-mono">{selectedProject.title}</span>
        </div>

        {/* Title & Tags */}
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-1.5">
            <h1 className="text-sm md:text-base font-semibold text-foreground line-clamp-1">
              人工智能入门 - 基础知识阶段
            </h1>
            <span className="text-[10px] px-2 py-0.5 font-mono rounded-[2px] border border-accent/30 text-accent bg-accent/10">📖 第 1 章</span>
            <span className="text-[10px] px-2 py-0.5 font-mono rounded-[2px] border border-amber-500/30 text-amber-400 bg-amber-500/10">⭐ 难度：中等</span>
          </div>

          {/* Status Badges */}
          <div className="flex items-center gap-1.5 flex-wrap text-[10px]">
            <span className="px-2 py-0.5 rounded-[2px] border border-emerald-500/30 text-emerald-400 bg-emerald-500/10">✓ 已掌握 (5/20)</span>
            <span className="px-2 py-0.5 rounded-[2px] border border-blue-500/30 text-blue-400 bg-blue-500/10">⏳ 学习中 (3/20)</span>
            <span className="px-2 py-0.5 rounded-[2px] border border-gray-500/30 text-gray-400 bg-gray-800/50">○ 待学 (12/20)</span>
          </div>
        </div>

        {/* Progress Circle — Terminal Style */}
        <div className="ml-4 relative">
          <div className="w-12 h-12 border-2 border-primary/30 flex items-center justify-center bg-card/50 relative rounded-[2px]">
            <div className="absolute inset-0 border-2 border-primary/20 animate-pulse rounded-[2px]"></div>
            <span className="text-xs font-bold text-accent z-10">{selectedProject.progress.pct}%</span>
          </div>
          <div className="text-[10px] text-muted text-center mt-1 font-mono">进度</div>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="px-4 py-2 border-b border-border/20 bg-secondary/20">
        <div className="flex gap-1">
          {['content', 'practice', 'notes', 'resources'].map((tab) => {
            const key = tab as TabKey
            return (
              <button
                key={key}
                onClick={() => setTabKey(key)}
                className={`tab-terminal flex-1 text-[10px] font-medium ${
                  tabKey === key
                    ? 'active text-accent border-t-2 border-accent'
                    : 'border-t-2 border-transparent hover:border-accent/30'
                }`}
              >
                {TAB_LABELS[key]}
              </button>
            )
          })}
        </div>
      </div>

      {/* Tab Content — Scrollable Area */}
      <div className="flex-1 overflow-auto px-4 py-3">
        {tabKey === 'content' && (
          <div className="max-w-4xl space-y-4">
            <section>
              <h2 className="text-xs font-semibold text-foreground mb-2 flex items-center gap-1.5">
                <ScrollTextIcon className="w-3 h-3 text-accent" />
                学习目标
              </h2>
              <div className="glass-card rounded-[2px] p-3 text-xs leading-relaxed border border-primary/10 bg-secondary/40">
                掌握机器学习的基本概念、算法和实际应用，能够独立完成简单的机器学习项目。
              </div>
            </section>

            <section>
              <h2 className="text-xs font-semibold text-foreground mb-2 flex items-center gap-1.5">
                <BookOpenIcon className="w-3 h-3 text-accent" />
                核心内容
              </h2>
              <div className="space-y-2">
                <div className="glass-card rounded-[2px] p-3 border border-border/20 bg-secondary/40 hover:border-primary/30 transition-colors text-xs">
                  <div className="font-medium text-accent mb-0.5">1.1 机器学习概述</div>
                  <div className="text-muted/80">了解机器学习的基本类型：监督学习、无监督学习和强化学习。</div>
                </div>
                <div className="glass-card rounded-[2px] p-3 border border-border/20 bg-secondary/40 hover:border-primary/30 transition-colors text-xs">
                  <div className="font-medium text-accent mb-0.5">1.2 数据预处理</div>
                  <div className="text-muted/80">学习如何处理缺失值、标准化数据和特征工程。</div>
                </div>
                <div className="glass-card rounded-[2px] p-3 border border-border/20 bg-secondary/40 hover:border-primary/30 transition-colors text-xs">
                  <div className="font-medium text-accent mb-0.5">1.3 基础算法</div>
                  <div className="text-muted/80">理解线性回归、逻辑回归、决策树等经典算法的原理。</div>
                </div>
              </div>
            </section>

            <section>
              <h2 className="text-xs font-semibold text-foreground mb-2 flex items-center gap-1.5">
                <GitBranchIcon className="w-3 h-3 text-accent" />
                前置知识
              </h2>
              <div className="grid grid-cols-3 gap-2">
                <div className="glass-card rounded-[2px] p-3 text-center border border-border/20 bg-secondary/40">
                  <div className="text-xl mb-0.5">📐</div>
                  <div className="text-xs text-muted font-mono">线性代数</div>
                </div>
                <div className="glass-card rounded-[2px] p-3 text-center border border-border/20 bg-secondary/40">
                  <div className="text-xl mb-0.5">📊</div>
                  <div className="text-xs text-muted font-mono">概率统计</div>
                </div>
                <div className="glass-card rounded-[2px] p-3 text-center border border-border/20 bg-secondary/40">
                  <div className="text-xl mb-0.5">💻</div>
                  <div className="text-xs text-muted font-mono">Python编程</div>
                </div>
              </div>
            </section>
          </div>
        )}

        {tabKey === 'practice' && (
          <div className="max-w-4xl h-full">
            <div className="glass-card rounded-[2px] p-3 h-full border border-border/20 bg-secondary/40">
              <h2 className="text-xs font-semibold text-foreground mb-2 flex items-center gap-1.5">
                <FileTextIcon className="w-3 h-3 text-accent" />
                实操练习区
              </h2>
              <div className="code-block mb-2 text-emerald-400">
                <div className="mb-1">```python</div>
                <div># 在这里编写代码进行实践练习</div>
                <div>def hello_world():</div>
                <div>&nbsp;&nbsp;print("Hello, Learn Everything!")</div>
                <div>```</div>
              </div>
              <div className="flex gap-1.5">
                <Button variant="outline" className="text-xs border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/10 px-2 py-1">
                  ▶ 运行
                </Button>
                <Button variant="outline" className="text-xs border-border/30 hover:bg-secondary/50 px-2 py-1">
                  ⏹ 清空
                </Button>
                <Button variant="outline" className="text-xs border-amber-500/30 text-amber-400 hover:bg-amber-500/10 px-2 py-1">
                  💾 保存
                </Button>
              </div>
            </div>
          </div>
        )}

        {tabKey === 'notes' && (
          <div className="max-w-4xl">
            <div className="glass-card rounded-[2px] p-3 h-full border border-border/20 bg-secondary/40">
              <h2 className="text-xs font-semibold text-foreground mb-2">✍️ 学习笔记</h2>
              <textarea
                className="w-full h-full bg-transparent border-none resize-none text-xs leading-relaxed text-muted/80 focus:outline-none placeholder-text-muted/50"
                placeholder="记录你的学习心得、问题和总结...这里支持 Markdown 格式。&#10;&#10;例如：&#10;- [ ] 待办事项&#10;- [x] 已完成任务"
              ></textarea>
            </div>
          </div>
        )}

        {tabKey === 'resources' && (
          <div className="max-w-4xl">
            <div className="glass-card rounded-[2px] p-3 h-full border border-border/20 bg-secondary/40">
              <h2 className="text-xs font-semibold text-foreground mb-2 flex items-center gap-1.5">
                📚 学习资料
              </h2>
              <div className="space-y-2">
                <div className="flex items-center gap-2 p-2 bg-secondary/30 rounded-[2px] border border-border/20 hover:bg-primary/5 transition-colors text-xs">
                  <span>📄</span>
                  <div className="flex-1">
                    <div className="text-foreground font-medium">推荐书籍</div>
                    <div className="text-muted text-[10px]">《机器学习实战》· Peter Harrington</div>
                  </div>
                </div>
                <div className="flex items-center gap-2 p-2 bg-secondary/30 rounded-[2px] border border-border/20 hover:bg-primary/5 transition-colors text-xs">
                  <span>▶️</span>
                  <div className="flex-1">
                    <div className="text-foreground font-medium">视频教程</div>
                    <div className="text-muted text-[10px]">吴恩达 Machine Learning 课程 (Coursera)</div>
                  </div>
                </div>
                <div className="flex items-center gap-2 p-2 bg-secondary/30 rounded-[2px] border border-border/20 hover:bg-primary/5 transition-colors text-xs">
                  <span>🔗</span>
                  <div className="flex-1">
                    <div className="text-foreground font-medium">在线文档</div>
                    <div className="text-muted text-[10px]">Scikit-learn 官方文档</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </main>
  )
}

// ==================== 主 Layout 组件 ====================
export default function DashboardLayout() {
  const pathname = usePathname()
  const router = useRouter()
  const [selectedProject, setSelectedProject] = useState<Project | null>(null)
  const [tabKey, setTabKey] = useState<TabKey>('content')
  const [expandedNodes, setExpandedNodes] = useState<Set<string>>(new Set(['1']))
  const [sidebarOpen, setSidebarOpen] = useState(true)

  // 移动端 sidebar 开关
  const toggleSidebar = () => setSidebarOpen(!sidebarOpen)

  useEffect(() => {
    // 首次挂载时自动选择第一个项目
    if (!selectedProject && MOCK_PROJECTS.length > 0) {
      setSelectedProject(MOCK_PROJECTS[0])
    }
  }, [selectedProject])

  // 切换节点展开/折叠
  const toggleExpand = (id: string) => {
    setExpandedNodes(prev => {
      const newSet = new Set(prev)
      if (newSet.has(id)) newSet.delete(id)
      else newSet.add(id)
      return newSet
    })
  }

  return (
    <div className="min-h-screen flex relative bg-background text-foreground overflow-hidden">
      {/* 移动端遮罩层 */}
      {!sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/50 backdrop-blur-sm lg:hidden"
          onClick={() => setSidebarOpen(false)}
        ></div>
      )}

      {/* 左侧 Sidebar */}
      <Sidebar
        selectedProject={selectedProject}
        setSelectedProject={setSelectedProject}
        courses={MOCK_COURSES}
        expandedNodes={expandedNodes}
        toggleExpand={toggleExpand}
        className={`transition-all duration-300 ease-in-out transform ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      />

      {/* 主内容区 */}
      <MainContent
        selectedProject={selectedProject}
        tabKey={tabKey}
        setTabKey={setTabKey}
      />

      {/* 右侧 AI 助手（始终可见） */}
      <AIGuidance />

      {/* 移动端 Sidebar 切换按钮 */}
      <button
        className="lg:hidden fixed top-3 left-3 z-50 p-1.5 rounded border border-primary/40 bg-primary/10 text-primary hover:bg-primary/20 transition-colors shadow-lg"
        onClick={toggleSidebar}
        aria-label={sidebarOpen ? '收起侧边栏' : '展开侧边栏'}
      >
        {sidebarOpen ? <XIcon className="w-5 h-5" /> : <MenuIcon className="w-5 h-5" />}
      </button>
    </div>
  )
}
