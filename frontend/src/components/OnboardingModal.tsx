'use client'
import React from 'react'
import { useRouter } from 'next/navigation'

export default function OnboardingModal({ onClose }: { onClose: () => void }) {
const router = useRouter()

  const handleStartConfig = () => {
    onClose()
    // 关闭弹窗后，模型配置表单就在下方
  }

  return (
    <div className="fixed inset-0 z-[60] flex items-center justify-center"
      style={{ background: 'rgba(2, 6, 23, 0.92)', backdropFilter: 'blur(8px)' }}
      onClick={e => { if (e.target === e.currentTarget) onClose() }}>
      <div className="glass-card rounded-2xl w-full max-w-md mx-4 p-0 border-cyan-700/40 animate-fade-in-up"
        onClick={e => e.stopPropagation()}>

        {/* Header */}
        <div className="border-b border-cyan-900/40 px-6 py-5">
          <h2 className="text-lg font-semibold text-cyan-100 font-mono tracking-wide">
            🚀 欢迎开启学习之旅
          </h2>
        </div>

        {/* Feature list */}
        <div className="px-6 py-5 space-y-4">
          {[
            ['🔑', '配置密钥', '填写 API Key 激活 AI 规划能力'],
            ['🎯', '设定主题', '输入感兴趣的主题生成学习路径'],
            ['🧠', '双模对话', '支持费曼技巧与苏格拉底提问模式'],
            ['📂', '温故测验', '做题与复习卡片巩固记忆'],
            ['📊', '学习面板', '可视化追踪每日学习进度'],
          ].map(([icon, title, desc]) => (
            <div key={title} className="flex items-start gap-3">
              <span className="text-lg flex-shrink-0 mt-0.5">{icon}</span>
              <div>
                <div className="text-sm font-mono text-cyan-300">{title}</div>
                <div className="text-xs text-gray-500 font-mono mt-0.5">{desc}</div>
              </div>
            </div>
          ))}
        </div>

        {/* Button */}
        <div className="border-t border-cyan-900/40 px-6 py-4">
          <button onClick={handleStartConfig}
            className="glow-button w-full py-2.5 text-sm tracking-widest uppercase font-mono rounded-lg">
            [ 立即开始配置 ]
          </button>
        </div>
      </div>
    </div>
  )
}