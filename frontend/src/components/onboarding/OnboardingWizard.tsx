'use client'
/**
 * 全屏分步新手指南（P0-5）
 *
 * 5 步流程：配置模型 → 规划学习路线 → 开始学习 → 巩固与检验 → 追踪与资料
 * 第 2 步嵌入「AI 学习闭环」流程图 + 4 条机制说明，展示技术深度
 * localStorage.guide.version 记录完成状态；localStorage.guide.progress 记录当前步
 */
import React, { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'

const GUIDE_VERSION = '1'

const STEPS = [
  { icon: '🔑', title: '配置模型', desc: '填入 API Key，激活 AI 规划与对话能力', action: '/quick-setup', btn: '去配置' },
  { icon: '🎯', title: '规划学习路线', desc: '输入学习主题，AI 生成三阶段学习路径', action: '/path-generator', btn: '去规划' },
  { icon: '📚', title: '开始学习', desc: '在工作台逐节攻克，AI 助教随时答疑', action: '/workbench', btn: '去学习' },
  { icon: '📝', title: '巩固与检验', desc: '间隔复习卡片 + 温故测验 + 错题回炉', action: '/quiz-test', btn: '去检验' },
  { icon: '📊', title: '追踪与资料', desc: '看板看进度，资料库上传文档做 RAG 问答', action: '/dashboard', btn: '去追踪' },
]

export default function OnboardingWizard({ onClose }: { onClose?: () => void }) {
  const router = useRouter()
  const [step, setStep] = useState(0)
  const [showWizard, setShowWizard] = useState(false)

  // 检查是否首次使用
  useEffect(() => {
    try {
      const done = localStorage.getItem('guide.version')
      if (done !== GUIDE_VERSION) {
        setShowWizard(true)
      }
    } catch { /* ignore */ }
  }, [])

  const goStep = (action: string) => {
    // 记录进度并跳转
    try { localStorage.setItem('guide.progress', String(step)) } catch { /* ignore */ }
    router.push(action)
  }

  const finish = () => {
    try { localStorage.setItem('guide.version', GUIDE_VERSION) } catch { /* ignore */ }
    setShowWizard(false)
    onClose?.()
  }

  const skip = () => {
    finish()
  }

  if (!showWizard) return null

  const current = STEPS[step]

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4"
      style={{ background: 'rgba(2, 6, 23, 0.95)', backdropFilter: 'blur(8px)' }}>
      <div className="glass-card rounded-[2xl] w-full max-w-2xl p-8 border-cyan-800/30 animate-fade-in-up max-h-[90vh] overflow-y-auto">
        {/* 头部 */}
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-lg font-semibold text-cyan-100 font-mono">
            欢迎使用学习引擎 — 5 步上手
          </h1>
          <button onClick={skip} className="text-xs text-gray-500 hover:text-gray-300 font-mono">
            跳过 →
          </button>
        </div>

        {/* 步骤指示器 */}
        <div className="flex gap-1.5 mb-6">
          {STEPS.map((s, i) => (
            <div key={i} className="flex-1 h-1.5 rounded-full transition-all duration-300"
              style={{ background: i <= step ? 'hsl(var(--primary))' : 'rgba(148,163,184,0.2)' }} />
          ))}
        </div>

        {/* 当前步骤内容 */}
        <div className="text-center py-6">
          <div className="text-6xl mb-4">{current.icon}</div>
          <h2 className="text-2xl font-semibold text-foreground mb-2">{current.title}</h2>
          <p className="text-sm text-gray-400 font-mono max-w-md mx-auto mb-8">{current.desc}</p>

          {/* 第 2 步：技术深度流程图 */}
          {step === 1 && <FlowDiagram />}

          <div className="flex gap-3 justify-center">
            <button
              onClick={() => goStep(current.action)}
              className="px-8 py-3 rounded-lg text-sm font-mono tracking-widest bg-primary text-primary-foreground hover:bg-primary/90 transition-colors"
            >
              {current.btn} →
            </button>
            {step < STEPS.length - 1 && (
              <button
                onClick={() => setStep(s => s + 1)}
                className="px-6 py-3 rounded-lg text-sm font-mono text-gray-400 border border-border/40 hover:text-cyan-300 transition-colors"
              >
                下一步
              </button>
            )}
          </div>
        </div>

        {/* 底部：完成/进度 */}
        <div className="border-t border-cyan-900/40 pt-4 flex items-center justify-between">
          <span className="text-xs text-gray-500 font-mono">第 {step + 1} / {STEPS.length} 步</span>
          {step === STEPS.length - 1 ? (
            <button onClick={finish} className="text-xs font-mono text-emerald-400 hover:text-emerald-300">
              ✓ 完成引导，开始使用
            </button>
          ) : (
            <button onClick={finish} className="text-xs text-gray-500 hover:text-gray-300 font-mono">
              跳过剩余步骤
            </button>
          )}
        </div>
      </div>
    </div>
  )
}

/** AI 学习闭环流程图 + 机制说明（技术深度呈现） */
function FlowDiagram() {
  const mechanics = [
    { icon: '🗺️', title: '学习路径 DAG', desc: '前置依赖建模，自动规划学习顺序' },
    { icon: '🔄', title: 'FSRS 间隔复习', desc: '依据遗忘曲线调度卡片，最优时机复习' },
    { icon: '🧠', title: '长期记忆', desc: '从对话/测验自动提取错题与偏好，个性化后续内容' },
    { icon: '📁', title: 'RAG 资料库', desc: '上传文档 → 向量检索 → 对话引用作答' },
  ]

  return (
    <div className="mb-8 text-left">
      <div className="rounded-xl border border-cyan-800/40 bg-cyan-950/20 p-5 mb-4">
        <div className="text-xs font-mono text-cyan-300 mb-3 text-center">AI 学习闭环</div>
        <pre className="text-[10px] font-mono text-cyan-100/80 leading-relaxed overflow-x-auto">
{`输入主题 ──► AI 生成学习路径(DAG) ──► 逐节学习
   ▲                                │
   │                                ▼
个性化记忆 ◄── 错题/薄弱点提取 ── 测验批改 ◄── 复习(FSRS)
   ▲                                │
   └──────── 间隔重复调度 ◄─────────┘`}
        </pre>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {mechanics.map(m => (
          <div key={m.title} className="rounded-lg border border-cyan-900/40 bg-cyan-950/10 p-3">
            <div className="text-sm font-mono text-cyan-200 mb-1">{m.icon} {m.title}</div>
            <div className="text-xs text-gray-500 font-mono leading-relaxed">{m.desc}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
