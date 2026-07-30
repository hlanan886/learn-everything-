'use client'
import React from 'react'

import { useState, useEffect } from 'react'
import { useSearchParams, useRouter } from 'next/navigation'
import OnboardingModal from '@/components/OnboardingModal'
import { safeApi } from '@/lib/api'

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
  const [showGuide, setShowGuide] = useState(false)
  const [apiKey, setApiKey] = useState('')
  const [selectedModel, setSelectedModel] = useState(MODELS[0])
  const [customUrl, setCustomUrl] = useState('')
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    if (searchParams?.get('onboarding') === 'true') {
      setShowGuide(true)
    }
    const savedKey = localStorage.getItem('itnix_api_key')
    const savedModel = localStorage.getItem('itnix_model')
    const savedUrl = localStorage.getItem('itnix_base_url')
    if (savedKey) setApiKey(savedKey)
    if (savedModel) {
      const m = MODELS.find(x => x.id === savedModel)
      if (m) setSelectedModel(m)
    }
    if (savedUrl) setCustomUrl(savedUrl)
  }, [searchParams])

  const handleSave = async () => {
    // Save to localStorage
    localStorage.setItem('itnix_api_key', apiKey)
    localStorage.setItem('itnix_model', selectedModel.id)
    localStorage.setItem('itnix_base_url', customUrl)
    setSaved(true)
    setTimeout(() => {
      setSaved(false)
      router.push('/workbench')
    }, 1500)
  }

  return (
    <div className="relative z-10 min-h-screen py-8">
      {showGuide && <OnboardingModal onClose={() => setShowGuide(false)} />}
      <div id="model-config-form" className="max-w-2xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="glass-card rounded-[2xl] p-8">
          <h1 className="text-2xl font-semibold text-foreground mb-6">模型配置</h1>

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
