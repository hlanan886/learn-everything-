'use client'
import React from 'react'

import { useState, useEffect } from 'react'
import { useSearchParams, useRouter } from 'next/navigation'
import OnboardingModal from '@/components/OnboardingModal'
import { useLlmConfig } from '@/lib/llm-config'
import { useToast } from '@/hooks/useToast'

const MODELS = [
  { id: 'gpt-4', label: 'GPT-4', provider: 'OpenAI', baseUrl: 'https://api.openai.com/v1' },
  { id: 'gpt-3.5-turbo', label: 'GPT-3.5 Turbo', provider: 'OpenAI', baseUrl: 'https://api.openai.com/v1' },
  { id: 'claude-3', label: 'Claude 3', provider: 'Anthropic', baseUrl: 'https://api.anthropic.com' },
  { id: 'deepseek', label: 'DeepSeek', provider: 'DeepSeek', baseUrl: 'https://api.deepseek.com' },
  { id: 'custom', label: '自定义接入', provider: 'Custom', baseUrl: '', },
]

export default function QuickSetup() {
  const searchParams = useSearchParams()
  const router = useRouter()
  const { addToast, ToastComponent } = useToast()
  const { config, saveConfig, clearConfig, isConfigured } = useLlmConfig()
  const [showGuide, setShowGuide] = useState(false)
  const [apiKey, setApiKey] = useState('')
  const [selectedModel, setSelectedModel] = useState(MODELS[0])
  const [customUrl, setCustomUrl] = useState('')
  const [embedModel, setEmbedModel] = useState('')
  const [saved, setSaved] = useState(false)

  // 从全局 Store 读取已有配置（替代直接读 localStorage）
  useEffect(() => {
    if (searchParams?.get('onboarding') === 'true') {
      setShowGuide(true)
    }
    // Store 里已有配置则回显
    if (config.apiKey) {
      setApiKey(config.apiKey)
      if (config.baseUrl) setCustomUrl(config.baseUrl)
      if (config.model) {
        const m = MODELS.find(x => x.id === config.model)
        if (m) setSelectedModel(m)
      }
      if (config.embedModel) setEmbedModel(config.embedModel)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams])

  const handleSave = async () => {
    const baseUrl = selectedModel.id === 'custom' ? customUrl : selectedModel.baseUrl
    const ok = await saveConfig({
      apiKey,
      model: selectedModel.id,
      baseUrl,
      embedModel,
    })
    if (ok) {
      setSaved(true)
      addToast('✅ 配置已保存并同步到后端', 'success')
      setTimeout(() => {
        setSaved(false)
        router.push('/workbench')
      }, 1500)
    } else {
      addToast('⚠️ 已保存到本地，但同步后端失败（可重试）', 'warning')
    }
  }

  const handleClear = async () => {
    await clearConfig()
    setApiKey('')
    setEmbedModel('')
    addToast('已清除配置', 'info')
  }

  return (
    <div className="relative z-10 min-h-screen py-8">
      <ToastComponent />
      {showGuide && <OnboardingModal onClose={() => setShowGuide(false)} />}
      <div id="model-config-form" className="max-w-2xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="glass-card rounded-[2xl] p-8">
          <h1 className="text-2xl font-semibold text-foreground mb-2">模型配置</h1>

          {/* 已配置状态提示 + 清除 */}
          {isConfigured && (
            <div className="flex items-center justify-between mb-6 px-3 py-2 rounded bg-emerald-500/10 border border-emerald-500/30">
              <span className="text-xs font-mono text-emerald-400 flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-emerald-400" />
                已配置 API Key（可修改后重新保存）
              </span>
              <button
                onClick={handleClear}
                className="text-xs font-mono text-red-400 hover:text-red-300 border border-red-500/30 px-2 py-0.5 rounded"
              >
                清除
              </button>
            </div>
          )}

          <div className="space-y-6">
            {/* Model Selection */}
            <div>
              <label className="block text-sm font-medium text-muted mb-2 font-mono">模型 provider</label>
              <select
                value={selectedModel.id}
                onChange={(e) => setSelectedModel(MODELS.find(m => m.id === e.target.value) || MODELS[0])}
                className="w-full px-3 py-2 bg-secondary/40 border border-border/40 rounded-[2px] text-sm font-mono focus:outline-none focus:border-primary"
              >
                {MODELS.map(model => (
                  <option key={model.id} value={model.id}>
                    {model.label} ({model.provider})
                  </option>
                ))}
              </select>
            </div>

            {/* API Key */}
            <div>
              <label className="block text-sm font-medium text-muted mb-2 font-mono">API Key</label>
              <input
                type="password"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="请输入 API Key"
                className="w-full px-3 py-2 bg-secondary/40 border border-border/40 rounded-[2px] text-sm font-mono focus:outline-none focus:border-primary"
              />
            </div>

            {/* Custom URL (only for custom model) */}
            {selectedModel.id === 'custom' && (
              <div>
                <label className="block text-sm font-medium text-muted mb-2 font-mono">Base URL</label>
                <input
                  type="url"
                  value={customUrl}
                  onChange={(e) => setCustomUrl(e.target.value)}
                  placeholder="例如: http://localhost:8000"
                  className="w-full px-3 py-2 bg-secondary/40 border border-border/40 rounded-[2px] text-sm font-mono focus:outline-none focus:border-primary"
                />
              </div>
            )}

            {/* Embedding Model */}
            <div>
              <label className="block text-sm font-medium text-muted mb-2 font-mono">Embedding 模型（RAG 用）</label>
              <input
                type="text"
                value={embedModel}
                onChange={(e) => setEmbedModel(e.target.value)}
                placeholder={selectedModel.provider === 'OpenAI' ? 'text-embedding-ada-002' : 'text-embedding-v3'}
                className="w-full px-3 py-2 bg-secondary/40 border border-border/40 rounded-[2px] text-sm font-mono focus:outline-none focus:border-primary"
              />
              <p className="text-xs text-muted mt-1 font-mono">
                留空则按 provider 智能默认（OpenAI→text-embedding-ada-002，其他→text-embedding-v3）
              </p>
            </div>

            {/* Action Button */}
            <button
              onClick={handleSave}
              className="w-full bg-primary text-primary-foreground py-3 rounded-[2px] font-mono text-sm hover:bg-primary/90 transition-colors"
            >
              {saved ? '✓ 保存成功，正在跳转...' : '保存配置'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
