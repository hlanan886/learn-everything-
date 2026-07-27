'use client'
import { useState, useRef } from 'react'

interface ChatbotStaticProps {
  projectId: number | null
  nodeId: number | null
}

export default function ChatbotStatic({ projectId, nodeId }: ChatbotStaticProps) {
  const [messages, setMessages] = useState<
    { role: 'user' | 'assistant'; content: string }[]
  ]([
    {
      role: 'assistant',
      content: '你好！我是 AI 助教。基于当前知识点，你可以向我提问或深入探讨学习内容。',
    },
  ])
  const [input, setInput] = useState('')
  const [isSending, setIsSending] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  // Auto-scroll to bottom
  useEffect(() => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollTop = messagesEndRef.current.scrollHeight
    }
  }, [messages])

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!input.trim() || isSending) return

    // Add user message
    setMessages(prev => [...prev, { role: 'user', content: input }])
    setInput('')
    setIsSending(true)

    // Simulate assistant response (static demo)
    setTimeout(() => {
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: '这是一个静态的聊天界面演示。在 TASK-09 中，这个组件将升级为支持流式回复的实时聊天接口。',
        },
      ])
      setIsSending(false)
    }, 1000)
  }

  // Mode buttons - simple toggle
  const [activeMode, setActiveMode] = useState<'chat' | 'multiagent' | 'feynman' | 'socrates'>('chat')

  return (
    <div className="flex flex-col h-full">
      {/* Mode selection */}
      <div className="mb-3">
        <h3 className="text-sm font-semibold text-gray-700 mb-2">对话模式</h3>
        <div className="grid grid-cols-2 gap-1">
          <button
            onClick={() => setActiveMode('chat')}
            className={`px-2 py-1 rounded text-xs font-medium ${
              activeMode === 'chat'
                ? 'bg-blue-500 text-white'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            💡 答疑
          </button>
          <button
            onClick={() => setActiveMode('multiagent')}
            className={`px-2 py-1 rounded text-xs font-medium ${
              activeMode === 'multiagent'
                ? 'bg-blue-500 text-white'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            🤖 多 Agent
          </button>
          <button
            onClick={() => setActiveMode('feynman')}
            className={`col-span-2 px-2 py-1 rounded text-xs font-medium ${
              activeMode === 'feynman'
                ? 'bg-blue-500 text-white'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            🧑‍🏫 费曼 / 苏格拉底
          </button>
        </div>
      </div>

      {/* Message list */}
      <div
        ref={messagesEndRef}
        className="flex-1 bg-gray-50 rounded-lg border border-gray-200 p-3 overflow-y-auto space-y-2 mb-3"
        style={{ maxHeight: 'calc(100vh - 400px)' }}
      >
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`flex ${
              msg.role === 'user' ? 'justify-end' : 'justify-start'
            }`}
          >
            <div
              className={`max-w-xs rounded-lg p-3 ${
                msg.role === 'user'
                  ? 'bg-blue-500 text-white rounded-br-none'
                  : 'bg-white border border-gray-300 text-gray-800 rounded-bl-none'
              }`}
            >
              {msg.content}
            </div>
          </div>
        ))}
      </div>

      {/* Input area */}
      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="基于当前知识点提问..."
          disabled={isSending}
          className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <button
          type="submit"
          disabled={isSending || !input.trim()}
          className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors disabled:bg-gray-300 disabled:cursor-not-allowed"
        >
          {isSending ? '...' : '发送'}
        </button>
      </form>
    </div>
  )
}