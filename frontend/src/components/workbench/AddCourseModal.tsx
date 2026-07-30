'use client'
import React from 'react'

import { useState } from 'react'
import { Plus, Sparkles, CheckCircle, X, AlertCircle } from 'lucide-react'

interface AddCourseModalProps {
  projectId: number
}

const STAGE_OPTIONS = [
  { value: 'base', label: '🌱 基础阶段', desc: '适合入门，构建知识框架' },
  { value: 'strengthen', label: '💪 强化阶段', desc: '深入理解，攻克难点' },
  { value: 'sprint', label: '🔥 冲刺阶段', desc: '综合应用，快速突破' },
]

export default function AddCourseModal({ projectId }: AddCourseModalProps) {
  const [isOpen, setIsOpen] = useState(false)
  const [title, setTitle] = useState('')
  const [stage, setStage] = useState<'base' | 'strengthen' | 'sprint'>('base')
  const [code, setCode] = useState('')
  const [difficulty, setDifficulty] = useState(3)
  const [hours, setHours] = useState(2)
  const [desc, setDesc] = useState('')
  const [status, setStatus] = useState<string | null>(null)
  const [isAIGenerating, setAIGenerating] = useState(false)

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    setStatus(`✅ 已添加课程: ${title}`)
    setTimeout(() => {
      setIsOpen(false)
      setTitle('')
      setCode('')
      setDesc('')
      setStatus(null)
    }, 2000)
  }

  const handleAIGenerate = async () => {
    if (!title.trim()) {
      alert('请先填写课程标题！')
      return
    }
    setAIGenerating(true)
    setStatus('🤖 AI 正在生成教学内容...')
    try {
      await new Promise(resolve => setTimeout(resolve, 1500))
      // Simulate AI generating content based on title
      const generatedDesc = `这是关于「${title}」的课程内容。AI 助手将为你提供结构化的学习路径、关键知识点和练习题目。`
      setDesc(generatedDesc)
      setStatus('✅ AI 生成完成！内容已填入描述框')
    } catch (err) {
      setStatus('❌ 生成失败，请重试')
    } finally {
      setAIGenerating(false)
    }
  }

  const closeModal = () => {
    if (status && !status.startsWith('✅')) {
      // Ask if user really wants to cancel
      if (confirm('确定要取消添加吗？未保存的内容将会丢失。')) {
        setIsOpen(false)
        resetForm()
      }
    } else {
      setIsOpen(false)
      resetForm()
    }
  }

  const resetForm = () => {
    setTitle('')
    setStage('base')
    setCode('')
    setDifficulty(3)
    setHours(2)
    setDesc('')
    setStatus(null)
  }

  if (!isOpen) return (
    <button
      onClick={() => setIsOpen(true)}
      className="w-full mt-4 py-2.5 border border-cyan-900/40 text-cyan-400 text-xs font-mono hover:bg-cyan-950/30 hover:border-cyan-700/50 transition-all duration-200 flex items-center justify-center gap-2"
    >
      <Plus className="w-3.5 h-3.5" /> 添加课程节点
    </button>
  )

  return (
    <>
      {/* Overlay */}
      <div
        className="fixed inset-0 z-[40] bg-black bg-opacity-60 backdrop-blur-sm"
        onClick={closeModal}
        style={{ animation: 'fadeIn 0.2s ease-out' }}
      ></div>

      {/* Modal */}
      <div className="fixed inset-0 z-[50] flex items-center justify-center p-4" style={{ animation: 'slideIn 0.3s ease-out' }}>
        <div className="glass-card rounded-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto border-cyan-800/30" style={{ animation: 'scaleIn 0.3s ease-out' }}>
          {/* Header */}
          <div className="p-6 border-b border-cyan-900/40">
            <div className="flex items-start justify-between">
              <div>
                <h2 className="text-lg font-semibold text-cyan-100 font-mono">添加新课程节点</h2>
                <p className="text-xs text-gray-500 font-mono mt-1">项目 ID: #{projectId}</p>
              </div>
              <button
                onClick={closeModal}
                className="p-2 rounded-lg text-gray-500 hover:text-cyan-400 hover:bg-cyan-950/30 transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Status Banner */}
          {status && (
            <div className={`px-6 py-3 border-l-4 ${
              status.startsWith('✅') ? 'bg-emerald-950/30 border-emerald-700/50 text-emerald-400' :
              status.startsWith('❌') ? 'bg-red-950/30 border-red-700/50 text-red-400' :
              'bg-cyan-950/30 border-cyan-700/50 text-cyan-400'
            }`} style={{ animation: 'slideDown 0.3s ease-out' }}>
              <p className="text-sm font-mono">{status}</p>
            </div>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="p-6 space-y-5">
            {/* Title Field */}
            <div>
              <label className="block text-xs font-medium text-gray-400 mb-2 font-mono">课程标题 *</label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="例如：深度学习原理与实践"
                className="w-full px-4 py-2.5 border border-cyan-900/40 rounded-lg bg-cyan-950/30 text-gray-200 text-sm font-mono placeholder-gray-600 focus:outline-none focus:border-cyan-600 focus:ring-1 focus:ring-cyan-500/30"
                required
              />
            </div>

            {/* Stage and Code Row */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-gray-400 mb-2 font-mono">学习阶段</label>
                <select
                  value={stage}
                  onChange={(e) => setStage(e.target.value as any)}
                  className="w-full px-4 py-2.5 border border-cyan-900/40 rounded-lg bg-cyan-950/30 text-gray-200 text-sm font-mono placeholder-gray-600 focus:outline-none focus:border-cyan-600 focus:ring-1 focus:ring-cyan-500/30"
                >
                  {STAGE_OPTIONS.map(opt => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label} - {opt.desc}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-400 mb-2 font-mono">节点编号（可选）</label>
                <input
                  type="text"
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  placeholder="例如：1.1, 2.3"
                  className="w-full px-4 py-2.5 border border-cyan-900/40 rounded-lg bg-cyan-950/30 text-gray-200 text-sm font-mono placeholder-gray-600 focus:outline-none focus:border-cyan-600 focus:ring-1 focus:ring-cyan-500/30"
                />
              </div>
            </div>

            {/* Difficulty and Hours Row */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-gray-400 mb-2 font-mono">
                  难度等级: {difficulty}/5
                </label>
                <input
                  type="range"
                  value={difficulty}
                  onChange={(e) => setDifficulty(parseInt(e.target.value))}
                  min="1"
                  max="5"
                  className="w-full h-2 bg-cyan-950/50 rounded-[2px] appearance-none cursor-pointer accent-cyan-400 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-400 mb-2 font-mono">预估学时: {hours} 小时</label>
                <input
                  type="number"
                  value={hours}
                  onChange={(e) => setHours(Math.max(1, parseInt(e.target.value) || 1))}
                  min="1"
                  className="w-full px-4 py-2.5 border border-cyan-900/40 rounded-lg bg-cyan-950/30 text-gray-200 text-sm font-mono placeholder-gray-600 focus:outline-none focus:border-cyan-600 focus:ring-1 focus:ring-cyan-500/30"
                />
              </div>
            </div>

            {/* Description Field */}
            <div>
              <label className="block text-xs font-medium text-gray-400 mb-2 font-mono">课程描述</label>
              <textarea
                value={desc}
                onChange={(e) => setDesc(e.target.value)}
                rows={4}
                placeholder="详细描述这个课程的学习目标、主要内容..."
                className="w-full px-4 py-2.5 border border-cyan-900/40 rounded-lg bg-cyan-950/30 text-gray-200 text-sm font-mono placeholder-gray-600 focus:outline-none focus:border-cyan-600 focus:ring-1 focus:ring-cyan-500/30 resize-none"
              />
            </div>

            {/* AI Generation Button */}
            <div className="pt-2 border-t border-cyan-900/30">
              <button
                type="button"
                onClick={handleAIGenerate}
                disabled={isAIGenerating}
                className={`w-full py-2.5 rounded-lg border border-purple-700/50 text-purple-400 text-xs font-mono transition-all duration-200 flex items-center justify-center gap-2 ${
                  isAIGenerating
                    ? 'opacity-50 cursor-not-allowed'
                    : 'hover:bg-purple-950/30 hover:border-purple-600/50 hover:text-purple-300'
                }`}
              >
                {isAIGenerating ? (
                  <>
                    <Sparkles className="w-3.5 h-3.5 animate-spin" />
                    AI 生成中...
                  </>
                ) : (
                  <>
                    <Sparkles className="w-3.5 h-3.5" />
                    💡 AI 辅助生成内容
                  </>
                )}
              </button>
            </div>

            {/* Action Buttons */}
            <div className="flex gap-3 pt-4 border-t border-cyan-900/30">
              <button
                type="button"
                onClick={closeModal}
                className="flex-1 py-2.5 rounded-lg border border-cyan-900/40 text-gray-500 text-xs font-mono hover:bg-cyan-950/30 hover:text-gray-300 transition-all duration-200"
              >
                取消
              </button>
              <button
                type="submit"
                disabled={!title.trim()}
                className={`flex-1 py-2.5 rounded-lg text-xs font-mono tracking-widest uppercase transition-all duration-200 ${
                  title.trim()
                    ? 'bg-gradient-to-r from-cyan-600 to-blue-600 text-cyan-100 hover:from-cyan-500 hover:to-blue-500 shadow-md transform hover:translate-y-[-1px]'
                    : 'border border-cyan-900/40 text-gray-600 cursor-not-allowed opacity-50'
                }`}
              >
                {title.trim() ? (
                  <>
                    <CheckCircle className="inline w-3.5 h-3.5 mr-1.5" />
                    添加课程
                  </>
                ) : (
                  '添加课程'
                )}
              </button>
            </div>
          </form>
        </div>
      </div>
    </>
  )
}

