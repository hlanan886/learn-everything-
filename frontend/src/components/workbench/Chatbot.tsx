'use client'
import React from 'react'

import { useState, useRef, useEffect, useCallback } from 'react'
import {
  MessageCircle, Send, Sparkles, Volume2, Mic, CheckCircle, Clock,
  User2, Copy, Edit3, Trash2, RotateCw, ChevronDown, ChevronUp, Layers
} from 'lucide-react'
import { chatApi } from '@/lib/api'

type MessageRole = 'user' | 'assistant' | 'system'
type ChatMode = 'chat' | 'feynman' | 'socrates' | 'multi'
type ThinkingState = 'idle' | 'processing' | 'thinking'

interface ChatMessage {
  id: string
  role: MessageRole
  content: string
  timestamp: number
  mode?: ChatMode
  isTyping?: boolean
}

export default function Chatbot({ projectId, nodeId, workbenchState }: {
  projectId: number | null
  nodeId: number | null
  workbenchState: any | null
}) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [isSending, setIsSending] = useState(false)
  const [mode, setMode] = useState<ChatMode>('chat')
  const [showModeMenu, setShowModeMenu] = useState(false)
  const [thoughts, setThoughts] = useState<string[]>([])
  const [savedHistory, setSavedHistory] = useState<ChatMessage[]>([])
  const endRef = useRef<HTMLDivElement>(null)
  const abortController = useRef<AbortController | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  // Initialize with welcome message
  useEffect(() => {
    if (nodeId && workbenchState?.currentNode) {
      setMessages([
        {
          id: 'welcome',
          role: 'assistant',
          content: `👋 你好！我是 AI 助教。当前正在学习：${workbenchState.currentNode.title}\n\n我可以提供三种模式帮助：\n💬 **普通答疑** - 直接解答你的问题\n👨‍🏫 **费曼模式** - 通过提问引导你讲解知识点\n🤔 **苏格拉底模式** - 用启发式问题帮助你独立思考`,
          timestamp: Date.now(),
          mode: 'chat'
        }
      ])
    } else if (!nodeId) {
      setMessages([
        {
          id: 'welcome',
          role: 'system',
          content: '请先在左侧选择项目和学习节点，然后开始与 AI 助教对话。',
          timestamp: Date.now()
        }
      ])
    }
  }, [nodeId, workbenchState?.currentNode?.title])

  // Auto-scroll to bottom
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages])

  // Mode menu options
  const MODES = [
    { value: 'chat', label: '普通答疑', icon: MessageCircle, desc: 'AI 直接解答你的问题' },
    { value: 'feynman', label: '费曼教学', icon: User2, desc: '通过提问引导你讲解知识要点' },
    { value: 'socrates', label: '苏格拉底启发', icon: Sparkles, desc: '用提问方式启发你独立思考' },
    { value: 'multi', label: '多Agent协作', icon: Layers, desc: 'Planner→Teacher→Critic→Tutor 链式深度分析' },
  ] as const

  // Handle form submission — 真实调用后端（SSE 流式，失败降级整段）
  const handleSubmit = useCallback(async (e: React.FormEvent) => {
    e.preventDefault()
    if (!input.trim() || !nodeId || isSending) return

    // Add user message
    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: input,
      timestamp: Date.now()
    }

    setMessages(prev => [...prev, userMessage])
    setInput('')
    setIsSending(true)

    // Show thinking state temporarily
    const thinkingId = 'thinking-' + Date.now()
    setMessages(prev => [...prev, {
      id: thinkingId,
      role: 'assistant',
      content: '',
      timestamp: Date.now(),
      isTyping: true
    }])

    // 构建对话历史（不含 thinking 占位）
    const history = messages
      .filter(m => m.role === 'user' || m.role === 'assistant')
      .filter(m => !m.isTyping)
      .slice(-8)
      .map(m => ({ role: m.role, content: m.content }))

    // 尝试 SSE 流式
    try {
      const controller = new AbortController()
      abortController.current = controller

      // 流式端点
      const resp = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: projectId,
          node_id: nodeId,
          message: input,
          mode,
          history,
        }),
        signal: controller.signal,
      })

      if (!resp.ok || !resp.body) {
        throw new Error(`HTTP ${resp.status}`)
      }

      const reader = resp.body.getReader()
      const decoder = new TextDecoder()
      let full = ''

      // 用 thinking 占位承载流式内容
      setMessages(prev => prev.map(m =>
        m.id === thinkingId ? { ...m, content: '', isTyping: false } : m
      ))

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        const text = decoder.decode(value, { stream: true })
        // 解析 SSE：data: xxx
        for (const line of text.split('\n')) {
          const trimmed = line.trim()
          if (!trimmed.startsWith('data:')) continue
          const payload = trimmed.slice(5).trim()
          if (payload === '[DONE]' || payload === '[ERROR]') continue
          if (payload === '[ERROR]') {
            throw new Error('流式生成失败')
          }
          full += payload
          const snapshot = full
          setMessages(prev => prev.map(m =>
            m.id === thinkingId ? { ...m, content: snapshot } : m
          ))
        }
      }

      if (!full.trim()) {
        throw new Error('模型返回为空')
      }

      // 流式完成：把 thinking 占位转成正式 assistant 消息
      setMessages(prev => prev.map(m =>
        m.id === thinkingId
          ? { ...m, id: 'assistant-' + Date.now(), content: full, isTyping: false, mode }
          : m
      ))
    } catch (error: any) {
      // 流式失败 → 移除 thinking 占位，降级整段调用
      setMessages(prev => prev.filter(m => m.id !== thinkingId))
      console.error('SSE 流式失败，降级整段:', error)
      try {
        const result = await chatApi.sendMessage(projectId || 0, nodeId, input, mode, history)
        const assistantMessage: ChatMessage = {
          id: 'assistant-' + Date.now(),
          role: 'assistant',
          content: result.reply,
          timestamp: Date.now(),
          mode
        }
        setMessages(prev => [...prev, assistantMessage])
      } catch (err2: any) {
        setMessages(prev => [...prev, {
          id: 'error-' + Date.now(),
          role: 'assistant',
          content: `❌ 连接失败：${err2?.message || '请检查后端服务是否已启动、是否已配置 API Key'}`,
          timestamp: Date.now()
        }])
      }
    } finally {
      setIsSending(false)
      abortController.current = null
    }
  }, [input, nodeId, isSending, mode, projectId, messages])

  // 结束费曼并总结 → 触发记忆提取
  const handleExtractMemories = useCallback(async () => {
    if (!nodeId || !projectId) return
    try {
      const res = await chatApi.extractMemories('feynman', projectId, nodeId)
      setMessages(prev => [...prev, {
        id: 'extract-' + Date.now(),
        role: 'system',
        content: `✅ 已从对话中提取 ${res.extracted} 条记忆，将用于个性化后续学习`,
        timestamp: Date.now()
      }])
    } catch (err: any) {
      setMessages(prev => [...prev, {
        id: 'extract-err-' + Date.now(),
        role: 'system',
        content: `⚠️ 记忆提取失败：${err?.message || '请先进行几轮对话'}（若为接口未就绪，属正常）`,
        timestamp: Date.now()
      }])
    }
  }, [nodeId, projectId])

  // Copy message handler
  const copyMessage = (content: string) => {
    navigator.clipboard.writeText(content).then(() => {
      // Show toast notification
      setMessages(prev => [...prev, {
        id: 'toast-' + Date.now(),
        role: 'system',
        content: '✅ 已复制到剪贴板',
        timestamp: Date.now()
      }])
      setTimeout(() => {
        setMessages(prev => prev.filter(m => m.id !== 'toast-' + Date.now()))
      }, 2000)
    })
  }

  // Clear all messages
  const clearMessages = () => {
    if (confirm('确定要清空当前对话历史吗？')) {
      setMessages([])
      setSavedHistory([])
    }
  }

  // Save current conversation
  const saveConversation = () => {
    if (messages.length > 0) {
      setSavedHistory([...messages])
      // Show success feedback
      setMessages(prev => [...prev, {
        id: 'saved-' + Date.now(),
        role: 'system',
        content: '✓ 对话已保存到本地历史',
        timestamp: Date.now()
      }])
    }
  }

  return !nodeId ? (
    <div className="flex flex-col h-full items-center justify-center text-gray-500 px-4">
      <div className="text-6xl mb-4 opacity-30">🔧</div>
      <p className="text-xs font-mono text-center">请在左侧选择课程节点后开始对话</p>
    </div>
  ) : (
    <div className="flex flex-col h-full border border-cyan-900/40 rounded-xl bg-cyan-950/20 backdrop-blur-sm overflow-hidden shadow-lg">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-cyan-900/30 bg-cyan-950/40">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-full bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center">
            <span className="text-white text-xs">🤖</span>
          </div>
          <div>
            <h3 className="text-xs font-mono text-cyan-200">AI 助教</h3>
            <p className="text-[10px] text-gray-500 font-mono">
              {workbenchState?.currentNode?.title || '当前节点'}
            </p>
          </div>
        </div>

        {/* Mode Selector Dropdown */}
        <div className="relative">
          <button
            onClick={() => setShowModeMenu(!showModeMenu)}
            className={`p-2 rounded-lg transition-colors ${showModeMenu ? 'bg-cyan-950/50' : 'hover:bg-cyan-950/30'}`}
          >
            {(() => {
              const FoundIcon = MODES.find(m => m.value === mode)?.icon;
              return FoundIcon ? <FoundIcon className="w-4 h-4 text-cyan-400" /> : null;
            })()}
          </button>

          {showModeMenu && (
            <div className="absolute right-0 mt-2 w-48 border border-cyan-900/40 rounded-lg overflow-hidden backdrop-blur-md" style={{ background: 'rgba(2,6,23,0.95)' }}>
              {MODES.map(opt => (
                <button
                  key={opt.value}
                  onClick={() => {
                    setMode(opt.value as ChatMode)
                    setShowModeMenu(false)
                  }}
                  className={`w-full px-3 py-2.5 text-left text-sm font-mono transition-all duration-200 flex items-start gap-2 ${
                    mode === opt.value ? 'bg-cyan-950/50 text-cyan-300 border border-cyan-700/50' : 'text-gray-400 hover:bg-cyan-950/30 hover:text-cyan-300'
                  }`}
                >
                  <opt.icon className="w-4 h-4 flex-shrink-0 text-accent mt-0.5" />
                  <div className="flex-1">
                    <div className="font-medium">{opt.label}</div>
                    <div className="text-[10px] text-gray-500 mt-0.5">{opt.desc}</div>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      /* Messages Area */
      <div ref={endRef} className="flex-1 p-4 overflow-y-auto space-y-4 bg-cyan-950/10" style={{ maxHeight: 'calc(100vh - 280px)' }}>
        {messages.map((msg) => (
          <div key={msg.id} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {msg.role !== 'system' && (
              <div className={`max-w-[80%] rounded-2xl p-3.5 text-sm leading-relaxed font-mono ${
                msg.role === 'user'
                  ? 'bg-gradient-to-r from-cyan-600/30 to-blue-600/30 text-cyan-100 border border-cyan-700/50 shadow-md'
                  : 'bg-cyan-950/40 text-gray-200 border border-cyan-900/50'
              } ${msg.isTyping ? 'animate-pulse' : ''}`}
              >
                {msg.isTyping ? (
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 bg-cyan-400 rounded-full animate-bounce"></div>
                    <div className="w-2 h-2 bg-cyan-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                    <div className="w-2 h-2 bg-cyan-400 rounded-full animate-bounce" style={{ animationDelay: '0.4s' }}></div>
                  </div>
                ) : (
                  <>
                    {msg.content.split('\n').map((line, i) => (
                      <div key={i}>{line}</div>
                    ))}
                    <div className="flex items-center gap-2 mt-2 pt-2 border-t border-cyan-900/30">
                      <span className="text-[10px] text-gray-500 font-mono">
                        {new Date(msg.timestamp).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })}
                      </span>
                      <button
                        onClick={() => copyMessage(msg.content)}
                        className="ml-auto text-cyan-500 hover:text-cyan-400 text-[10px] font-mono transition-colors"
                        title="复制内容"
                      >
                        <Copy className="w-3 h-3" />
                      </button>
                    </div>
                  </>
                )}
              </div>
            )}
          </div>
        ))}

        {/* Empty State */}
        {messages.length === 0 && (
          <div className="text-center py-12">
            <div className="text-5xl mb-3 opacity-30">💭</div>
            <p className="text-xs text-gray-500 font-mono">输入问题开始对话...</p>
          </div>
        )}
      </div>

      {/* Input Area */}
      <div className="px-4 py-3 border-t border-cyan-900/30 bg-cyan-950/30">
        <form onSubmit={handleSubmit} className="relative">
          <input
            ref={inputRef}
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={isSending ? 'AI 思考中...' : '基于当前知识点提问...'}
            disabled={isSending}
            className={`w-full pr-12 px-4 py-3 rounded-xl border ${isSending ? 'border-cyan-900/50 bg-cyan-950/40 text-gray-400' : 'border-cyan-900/40 bg-cyan-950/30 text-gray-200 focus:border-cyan-600 focus:ring-1 focus:ring-cyan-500/30'} font-mono text-sm placeholder-gray-600 outline-none transition-all duration-200`}
            autoComplete="off"
          />

          {/* Send Button */}
          <button
            type="submit"
            disabled={!input.trim() || isSending}
            className={`absolute right-3 top-1/2 transform -translate-y-1/2 w-10 h-10 rounded-lg flex items-center justify-center transition-all duration-200 ${
              !input.trim() || isSending
                ? 'border border-cyan-900/40 text-gray-500 cursor-not-allowed'
                : 'bg-cyan-600 text-cyan-100 hover:bg-cyan-500 hover:shadow-md transform hover:-translate-y-0.5'
            }`}
          >
            {isSending ? (
              <Clock className="w-4 h-4 animate-spin" />
            ) : (
              <Send className="w-4 h-4" />
                            )}
          </button>
        </form>

        {/* Mode Indicator */}
        <div className="flex justify-between items-center mt-2">
          <span className="text-[10px] text-gray-500 font-mono">
            当前模式：<span className="text-cyan-400">{MODES.find(m => m.value === mode)?.label || '普通答疑'}</span>
          </span>
          <div className="flex gap-2">
            {(mode === 'feynman' || mode === 'chat') && (
              <button
                onClick={handleExtractMemories}
                className="px-2.5 py-1.5 rounded border border-cyan-900/40 text-[10px] font-mono text-cyan-500 hover:bg-cyan-950/30 hover:text-cyan-300 transition-all"
                title="结束并总结，提取学习记忆"
              >
                🧠 总结
              </button>
            )}
            <button
              onClick={saveConversation}
              className="px-2.5 py-1.5 rounded border border-cyan-900/40 text-[10px] font-mono text-gray-500 hover:bg-cyan-950/30 hover:text-gray-300 transition-all"
              title="保存对话"
            >
              💾
            </button>
            <button
              onClick={clearMessages}
              className="px-2.5 py-1.5 rounded border border-cyan-900/40 text-[10px] font-mono text-gray-500 hover:bg-red-950/30 hover:text-red-300 transition-all"
              title="清空对话"
            >
              🗑️
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
