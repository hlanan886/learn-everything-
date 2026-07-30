'use client'
import React from 'react'

import { useState, useRef, useEffect, useCallback } from 'react'
import {
  MessageCircle, Send, Sparkles, Volume2, Mic, CheckCircle, Clock,
  User2, Copy, Edit3, Trash2, RotateCw, ChevronDown, ChevronUp
} from 'lucide-react'

type MessageRole = 'user' | 'assistant' | 'system'
type ChatMode = 'chat' | 'feynman' | 'socrates'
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
  ] as const

  // Handle form submission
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
    setMessages(prev => [...prev, {
      id: 'thinking-' + Date.now(),
      role: 'assistant',
      content: '正在思考...',
      timestamp: Date.now(),
      isTyping: true
    }])

    try {
      // This would be replaced with actual API call when backend is ready
      // For now, simulate response
      await new Promise(resolve => setTimeout(resolve, 1000 + Math.random() * 2000))

      // Remove typing indicator
      setMessages(prev => prev.filter(m => !m.isTyping))

      // Generate mock response based on mode and question
      let response = ''
      switch (mode) {
        case 'chat':
          response = `关于「${workbenchState?.currentNode?.title || '这个知识点'}」的问题：${input}\n\n💡 这是一个很好的问题！在 AI 模型完善后，我将在这里给出详细解答。你可以尝试先思考这个问题的关键点，或者使用费曼模式来深入理解。\n\n如需更多帮助，可以点击右下角的"..."按钮切换不同的对话模式。`
          break
        case 'feynman':
          response = `很好！让我们试试费曼学习法。为了更好地理解「${workbenchState?.currentNode?.title || '这个概念'}」，你能用自己的话解释一下：\n\n1. 你认为这个知识点的核心是什么？\n2. 如果要用一个生活中的例子来类比，你会怎么说？\n3. 目前有哪些地方是你觉得不太清楚的？\n\n告诉我你的想法，我会继续引导你深入思考。`
          break
        case 'socrates':
          response = `让我问你几个小问题，一起来探索答案吧：\n\n🤔 你觉得这个知识点主要解决什么问题？\n🤔 它和你之前学过的哪些内容有关联？\n🤔 如果让你向别人解释这个概念，你会从哪方面开始？\n\n这些问题的答案可能就在你心里，我们一起把它挖掘出来。`
          break
        default:
          response = `收到关于「${workbenchState?.currentNode?.title || '这个主题'}」的提问：${input}\n\n感谢你的思考！在完整的 AI 系统支持下，我将在稍后为你提供专业而深入的解答。保持这种主动探索的学习态度非常棒！`
      }

      const assistantMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: response,
        timestamp: Date.now(),
        mode
      }

      setMessages(prev => [...prev, assistantMessage])
    } catch (error: any) {
      console.error('Chat error:', error)
      setMessages(prev => [...prev, {
        id: 'error-' + Date.now(),
        role: 'assistant',
        content: `❌ 连接失败：${error?.message || '请检查后端服务是否已启动'}`,
        timestamp: Date.now()
      }])
    } finally {
      setIsSending(false)
    }
  }, [input, nodeId, isSending, mode, workbenchState?.currentNode?.title])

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
