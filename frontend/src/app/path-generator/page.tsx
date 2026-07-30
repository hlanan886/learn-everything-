'use client'
import React from 'react'
import { useState, useEffect } from 'react'
import { safeApi, studyApi, post } from '@/lib/api'
import { useToast } from '@/hooks/useToast'

interface RoadmapNode {
  code: string; title: string; description: string
  stage: string; est_hours: number; difficulty: number
  prerequisites: string[]; status?: string
}

interface RoadmapData {
  summary?: string
  stages: Array<{ stage: string; goal: string; nodes: RoadmapNode[] }>
}

export default function PathGenerator() {
  const { addToast } = useToast()
  const [projects, setProjects] = useState<any[]>([])
  const [topic, setTopic] = useState('')
  const [background, setBackground] = useState('')
  const [goal, setGoal] = useState('')
  const [weeklyHours, setWeeklyHours] = useState(10)
  const [generating, setGenerating] = useState(false)
  const [roadmap, setRoadmap] = useState<RoadmapData | null>(null)
  
  const [view, setView] = useState<'form' | 'preview'>('form')

  const removeNode = (si: number, ni: number) => {
    setRoadmap(r => {
      if (!r) return r
      const s = [...r.stages]
      s[si] = { ...s[si], nodes: s[si].nodes.filter((_, i) => i !== ni) }
      return { ...r, stages: s }
    })
  }

  const addNodeAt = (si: number) => {
    const title = prompt('新节点名称:')
    if (!title) return
    setRoadmap(r => {
      if (!r) return r
      const s = [...r.stages]
      const stage = s[si]
      const code = stage.stage.slice(0,2).toUpperCase() + String(stage.nodes.length + 1).padStart(2, '0')
      stage.nodes.push({ code, title, description: '自定义节点', stage: stage.stage, est_hours: 2, difficulty: 2, prerequisites: [] })
      return { ...r, stages: s }
    })
  }

  useEffect(() => {
    safeApi.getProjects().then(setProjects).catch(() => {})
  }, [])

  const handleGenerate = async () => {
    if (!topic.trim()) {
      addToast('请输入学习主题', 'warning')
      return
    }
    setGenerating(true)
    setRoadmap(null)
    try {
      // 1. 尝试调用后端 API
      let pid = projectId
      if (!pid) {
        const newProject = await post('/api/projects', { title: topic, topic, background, goal, weekly_hours: weeklyHours })
          .catch(() => null)
        if (newProject?.id) {
          pid = newProject.id
          setProjectId(pid)
        }
      }
      if (pid) {
        const result = await studyApi.generateRoadmap(pid, topic, background, goal, weeklyHours)
          .catch(() => null)
        if (result?.roadmap) {
          setRoadmap(typeof result.roadmap === 'string' ? JSON.parse(result.roadmap) : result.roadmap)
          setView('preview')
          addToast('✅ 学习路线生成成功！', 'success')
          setGenerating(false)
          return
        }
      }
      // 2. 降级：本地模拟
      await new Promise(r => setTimeout(r, 1000))
      const mockRoadmap: RoadmapData = {
        summary: '从基础到进阶的系统学习路径',
        stages: [
          { stage: 'base', goal: '掌握核心基础知识',
            nodes: [
              { code: 'B01', title: topic + '入门', description: '了解基本概念和原理', stage: 'base', est_hours: 3, difficulty: 1, prerequisites: [] },
              { code: 'B02', title: '核心概念', description: '深入学习关键知识点', stage: 'base', est_hours: 4, difficulty: 2, prerequisites: ['B01'] },
              { code: 'B03', title: '基础实践', description: '通过练习巩固基础', stage: 'base', est_hours: 3, difficulty: 2, prerequisites: ['B02'] },
            ]
          },
          { stage: 'strengthen', goal: '深入理解和实战应用',
            nodes: [
              { code: 'S01', title: '进阶技巧', description: '掌握高级用法和最佳实践', stage: 'strengthen', est_hours: 5, difficulty: 3, prerequisites: ['B03'] },
              { code: 'S02', title: '项目实战', description: '完成一个综合项目', stage: 'strengthen', est_hours: 8, difficulty: 4, prerequisites: ['S01'] },
            ]
          },
          { stage: 'sprint', goal: '挑战高难度任务',
            nodes: [
              { code: 'P01', title: '专题研究', description: '深入特定领域研究', stage: 'sprint', est_hours: 6, difficulty: 5, prerequisites: ['S02'] },
            ]
          },
        ]
      }
      setRoadmap(mockRoadmap)
      setView('preview')
      addToast('✅ 路线已生成（离线模式）', 'success')
    } catch (err) {
      addToast('❌ 生成失败：' + String(err), 'error')
    } finally {
      setGenerating(false)
    }
  }

  const stageMeta: Record<string, { icon: string; label: string; color: string }> = {
    base: { icon: '🌱', label: '基础阶段', color: 'border-emerald-700/50 text-emerald-400' },
    strengthen: { icon: '💪', label: '强化阶段', color: 'border-blue-700/50 text-blue-400' },
    sprint: { icon: '🔥', label: '冲刺阶段', color: 'border-purple-700/50 text-purple-400' },
  }

  if (view === 'preview' && roadmap) {
    return (
      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8 animate-fade-in-up relative z-10">
        <div className="glass-card rounded-[2xl] p-8 border-cyan-800/30">
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-3">
              <span className="text-2xl">🗺️</span>
              <div>
                <h1 className="text-xl font-semibold text-cyan-100">学习路线</h1>
                <p className="text-xs text-gray-500 mt-0.5 font-mono">{topic}</p>
              </div>
            </div>
            <div className="flex gap-2">
              <button onClick={() => { setView('form'); setRoadmap(null) }}
                className="px-4 py-2 rounded-lg text-xs font-mono border border-cyan-700/50 text-cyan-400 hover:bg-cyan-950/30 transition-colors">
                ← 返回修改
              </button>
              <button onClick={() => { setRoadmap(null); setTopic(''); setView('form') }}
                className="px-4 py-2 rounded-lg text-xs font-mono bg-primary text-primary-foreground hover:bg-primary/90 transition-colors">
                + 新建路线
              </button>
            </div>
          </div>

          {roadmap.summary && (
            <div className="text-sm text-gray-400 font-mono mb-6 p-4 rounded-lg bg-cyan-950/30 border border-cyan-900/40">
              📋 {roadmap.summary}
            </div>
          )}

          <div className="space-y-6">
            {roadmap.stages.map((stage, si) => {
              const meta = stageMeta[stage.stage] || { icon: '📌', label: stage.stage, color: 'text-gray-400' }
              return (
                <div key={stage.stage} className="glass-card rounded-xl p-5 border-l-4" style={{ borderLeftColor: 'hsl(var(--primary))' }}>
                  <div className="flex items-center gap-2 mb-4">
                    <span className="text-lg">{meta.icon}</span>
                    <div>
                      <h3 className={'text-sm font-semibold font-mono ' + meta.color}>{meta.label}</h3>
                      <p className="text-xs text-gray-500 font-mono mt-0.5">{stage.goal}</p>
                    </div>
                    <span className="ml-auto text-xs text-gray-500 font-mono">{stage.nodes.length} 个知识点</span>
                  </div>
                  <div className="space-y-2">
                    {(stage.nodes.length > 0 ? stage.nodes : []).map((node, idx) => {
                      const depNames = node.prerequisites.map(p =>
                        stage.nodes.find(n => n.code === p)
                      ).filter(Boolean).map(n => (n as any)?.title).join(', ')
                      return (
                        <div key={node.code} className="flex items-start gap-3 p-3 rounded-lg bg-cyan-950/20 border border-cyan-900/30 hover:border-cyan-700/50 transition-colors">
                          <span className="text-xs text-gray-500 font-mono mt-0.5 w-8 flex-shrink-0">{node.code}</span>
                          <div className="flex-1 min-w-0">
                            <div className="text-sm text-cyan-100 font-medium">{node.title}</div>
                            <div className="text-xs text-gray-500 font-mono mt-0.5">{node.description}</div>
                            {depNames && (
                              <div className="text-xs text-gray-600 font-mono mt-1">
                                前置: {depNames}
                              </div>
                            )}
                          </div>
                          <div className="flex items-center gap-2 flex-shrink-0 ml-2">
                            <span className="text-xs text-gray-500 font-mono">{'⭐'.repeat(node.difficulty)}</span>
                            <span className="text-xs text-gray-600 font-mono">{node.est_hours}h</span>
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </div>
              )
            })}
          </div>

          <div className="mt-6 p-4 rounded-lg bg-cyan-950/30 border border-cyan-900/40">
            <div className="flex items-center justify-between text-xs text-gray-500 font-mono">
              <span>💡 点击「返回修改」可调整参数重新生成</span>
              <span>📚 共 {roadmap.stages.reduce((s, st) => s + st.nodes.length, 0)} 个知识点</span>
            </div>
          </div>
        </div>
      </main>
    )
  }

  return (
    <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8 animate-fade-in-up relative z-10">
      <div className="glass-card rounded-[2xl] p-8 border-cyan-800/30">
        <div className="flex items-center gap-3 mb-8">
          <span className="text-2xl">🎯</span>
          <div>
            <h1 className="text-xl font-semibold text-cyan-100">生成学习路线</h1>
            <p className="text-xs text-gray-500 mt-0.5 font-mono">AI 将根据你的输入规划个性化学习路径</p>
          </div>
        </div>

        <div className="space-y-5">
          {/* 学习主题 */}
          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1.5 font-mono">学习主题 *</label>
            <input type="text" value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="例如：Python 机器学习入门"
              className="w-full px-4 py-2.5 rounded-lg font-mono text-sm text-foreground bg-secondary/40 border border-border/40 focus:outline-none focus:border-primary" />
          </div>

          {/* 学习背景 */}
          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1.5 font-mono">学习背景</label>
            <textarea value={background}
              onChange={(e) => setBackground(e.target.value)}
              placeholder="你的学习基础或当前水平（选填）"
              rows={3}
              className="w-full px-4 py-2.5 rounded-lg font-mono text-sm text-foreground bg-secondary/40 border border-border/40 focus:outline-none focus:border-primary resize-none" />
          </div>

          {/* 学习目标 */}
          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1.5 font-mono">学习目标</label>
            <textarea value={goal}
              onChange={(e) => setGoal(e.target.value)}
              placeholder="你希望通过学习达到什么目的？（选填）"
              rows={2}
              className="w-full px-4 py-2.5 rounded-lg font-mono text-sm text-foreground bg-secondary/40 border border-border/40 focus:outline-none focus:border-primary resize-none" />
          </div>

          {/* 每周时间 */}
          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1.5 font-mono">
              每周可投入: <span className="text-cyan-400">{weeklyHours} 小时</span>
            </label>
            <input type="range" min={2} max={40} step={1} value={weeklyHours}
              onChange={(e) => setWeeklyHours(parseInt(e.target.value))}
              className="w-full h-2 bg-cyan-950/50 rounded-lg appearance-none cursor-pointer accent-cyan-500" />
            <div className="flex justify-between text-xs text-gray-600 font-mono mt-1">
              <span>2h</span>
              <span>40h</span>
            </div>
          </div>

          {/* 已有项目参考 */}
          {projects.length > 0 && (
            <div>
              <label className="block text-xs font-medium text-gray-400 mb-2 font-mono">已有项目参考（点击复用）</label>
              <div className="flex flex-wrap gap-2">
                {projects.map((p) => (
                  <button key={p.id} onClick={() => { setTopic(p.topic || p.title); setBackground(p.background || ''); setGoal(p.goal || '') }}
                    className="px-3 py-1.5 rounded-lg text-xs font-mono bg-cyan-950/30 border border-cyan-900/40 text-cyan-300 hover:border-cyan-600/50 transition-colors">
                    {p.title}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* 生成按钮 */}
          <button onClick={handleGenerate} disabled={generating || !topic.trim()}
            className="w-full py-3 rounded-lg text-sm font-mono tracking-wider bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors flex items-center justify-center gap-2">
            {generating ? (
              <><span className="animate-pulse">⏳</span> AI 正在规划路线...</>
            ) : (
              <><span>🚀</span> 生成学习路线</>
            )}
          </button>
        </div>
      </div>
    </main>
  )
}