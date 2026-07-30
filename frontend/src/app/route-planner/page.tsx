'use client'
import React from 'react'

import { useState } from 'react'
import { safeApi } from '@/lib/api'
import Button from '@/components/ui/button'

// ==================== Range Slider 组件 ====================
const RangeSlider = ({ min, max, step, value, onChange }: {
  min: number
  max: number
  step: number
  value: number
  onChange: (val: number) => void
}) => {
  return (
    <div className="flex items-center gap-4">
      <span className="text-xs text-muted w-16 font-mono">{min}小时</span>
      <input
        type="range"
        min={min} max={max} step={step} value={value}
        onChange={(e) => onChange(parseInt(e.target.value))}
        className="w-full h-2 bg-secondary rounded-[2px] appearance-none cursor-pointer accent-primary focus:outline-none"
      />
      <span className="text-xs text-accent font-mono w-8 text-right">{value}</span>
    </div>
  )
}

export default function RoutePlanner() {
  const [formData, setFormData] = useState({
    topic: '',
    background: '',
    goal: '',
    weeklyHours: 10,
    stage: 'base' as 'base' | 'strengthen' | 'sprint'
  })
  const [isGenerating, setIsGenerating] = useState(false)

  const handleChange = (field: string, value: string | number) => {
    setFormData(prev => ({ ...prev, [field]: value }))
  }

  const handleGenerate = async () => {
    if (!formData.topic.trim()) {
      alert('请输入学习主题')
      return
    }
    setIsGenerating(true)
    try {
      await new Promise(resolve => setTimeout(resolve, 2000))
      alert(`✅「${formData.topic}'s 学习路线已生成！\n背景：${formData.background}\n目标：${formData.goal}`)
    } catch (err) {
      console.error(err)
      alert('生成失败，请重试')
    } finally {
      setIsGenerating(false)
    }
  }

  const resetForm = () => {
    setFormData({
      topic: '', background: '', goal: '', weeklyHours: 10, stage: 'base'
    })
  }

  return (
    <div className="relative z-10">
      <main className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="glass-card rounded-[2xl] p-8 border-b border-cyan-900/40 mb-6">
          <div className="flex items-center gap-3 mb-6">
            <span className="text-2xl">🎯</span>
            <div>
              <h1 className="text-xl font-semibold text-foreground">学习路线规划器</h1>
              <p className="text-xs text-muted font-mono mt-1">输入你想学的内容，AI 自动拆解成可执行的学习路径</p>
            </div>
          </div>

          {/* Topic Input */}
          <div className="mb-6">
            <label className="block text-xs font-medium text-muted mb-2 font-mono">选题 *</label>
            <input
              type="text"
              placeholder="例如：Python 机器学习入门"
              value={formData.topic}
              onChange={(e) => handleChange('topic', e.target.value)}
              className="w-full h-10 px-3 py-2 bg-secondary/40 border border-border/40 rounded-[2px] text-xs text-foreground focus:outline-none focus:border-primary"
            />
          </div>

          {/* Background and Goal Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
            <div>
              <label className="block text-xs font-medium text-muted mb-2 font-mono">背景</label>
              <textarea
                value={formData.background}
                onChange={(e) => handleChange('background', e.target.value)}
                placeholder="你的学习背景或当前水平..."
                rows={3}
                className="w-full px-3 py-2 bg-secondary/40 border border-border/40 rounded-[2px] text-sm resize-none focus:outline-none focus:border-primary text-foreground"
              ></textarea>
            </div>

            <div>
              <label className="block text-xs font-medium text-muted mb-2 font-mono">目标 *</label>
              <textarea
                value={formData.goal}
                onChange={(e) => handleChange('goal', e.target.value)}
                placeholder="你希望通过学习达到什么目的？"
                rows={3}
                className="w-full px-3 py-2 bg-secondary/40 border border-border/40 rounded-[2px] text-sm resize-none focus:outline-none focus:border-primary text-foreground"
              ></textarea>
            </div>
          </div>

          {/* Weekly Hours Slider */}
          <div className="mb-8">
            <label className="block text-xs font-medium text-muted mb-3 font-mono">每周投入时间</label>
            <RangeSlider
              min={5} max={30} step={1} value={formData.weeklyHours}
              onChange={(v) => handleChange('weeklyHours', v)}
            />
            <p className="text-xs text-muted mt-2 font-mono">根据你的实际时间安排，建议每周至少 5 小时才能保持学习节奏</p>
          </div>

          {/* Stage Selection */}
          <div className="mb-6">
            <label className="block text-xs font-medium text-muted mb-2 font-mono">学习阶段</label>
            <select
              value={formData.stage}
              onChange={(e) => handleChange('stage', e.target.value as any)}
              className="w-full px-3 py-2 bg-secondary/40 border border-border/40 rounded-[2px] text-xs font-mono text-foreground focus:outline-none focus:border-primary"
            >
              <option value="base">基础入门</option>
              <option value="strengthen">强化提升</option>
              <option value="sprint">冲刺进阶</option>
            </select>
          </div>

          {/* Action Buttons */}
          <div className="flex gap-3 justify-end">
            <Button variant="outline" size="sm" onClick={resetForm} className="text-xs font-mono">
              🔄 重新生成
            </Button>
            <Button variant="primary" size="sm" onClick={handleGenerate} disabled={isGenerating} className="text-xs font-mono">
              {isGenerating ? '⏳ 生成中...' : '🚀 生成学习路线'}
            </Button>
          </div>
        </div>

        {/* Loading Indicator */}
        {isGenerating && (
          <div className="glass-card rounded-[2xl] p-6 border border-primary/30">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-full border-2 border-accent/30 flex items-center justify-center">
                <span className="text-xl animate-pulse">🤖</span>
              </div>
              <div className="flex-1">
                <p className="text-sm font-medium text-foreground">AI 正在分析课程内容...</p>
                <div className="mt-2">
                  <div className="progress-terminal h-1 bg-card rounded-[2px] overflow-hidden">
                    <div className="progress-bar w-1/3 animate-pulse"></div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}
