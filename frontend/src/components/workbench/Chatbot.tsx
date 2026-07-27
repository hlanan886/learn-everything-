'use client'
import { useState, useRef, useEffect } from 'react'
import { type ChatMessage } from '@/types/shared/node' // Reusing NodeContent message format
import { ChatClient } from '@/lib/chatClient'

interface ChatbotProps {
  projectId: number | null
  nodeId: number | null
}

export default function Chatbot({ projectId, nodeId }: ChatbotProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([
    { role: 'assistant', content: '你好！我是 AI 助教。基于当前知识点，你可以向我提问或深入探讨学习内容。' }]
  )
  const [input, setInput] = useState('')
  const [isSending, setIsSending] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const chatClientRef = useRef<ChatClient | null>(null)

  // Auto-scroll to bottom
  useEffect(() => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollTop = messagesEndRef.current.scrollHeight
    }
  }, [messages])

  // Initialize ChatClient once on mount
  useEffect(() => {
    chatClientRef.current = new ChatClient()
    
    // Set up streaming callbacks
    if (chatClientRef.current) {
      let accumulatedText = ''
      
      chatClientRef.current.setMessageChunk((chunk) => {
        accumulatedText += chunk
        setMessages(prev => {
          const lastMessage = prev[prev.length - 1]
          if (lastMessage?.role === 'assistant') {
            return [...prev, { ...lastMessage, content: accumulatedText }]
          }
          return prev
        })
      })
      
      chatClientRef.current.setDoneCallback(() => {
        setIsSending(false)
      })
    }
  }, [])

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (chatClientRef.current) {
        chatClientRef.current.stop()
      }
    }
  }, [])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!input.trim() || !nodeId || isSending) return

    // Add user message
    setMessages(prev => [...prev, { role: 'user', content: input }])
    setInput('')
    setIsSending(true)

    try {
      // Use ChatClient to stream response
      if (chatClientRef.current) {
        chatClientRef.current.start(nodeId, input)
      } else {
        // Fallback
        await new Promise(resolve => setTimeout(resolve, 1000))
        setMessages(prev => [...prev, { 
          role: 'assistant', 
          content: '聊天功能正在初始化中... (TASK-09: SSE Streaming)' 
        }])
        setIsSending(false)
      }
    } catch (error) {
      console.error('Chat error:', error)
      setIsSending(false)
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: '连接失败，请检查后端服务是否运行。' 
      }])
    }
  }

  // Reset when nodeId changes (new node selected)
  useEffect(() => {
    if (!nodeId) {
      setMessages([{
        role: 'assistant',
        content: '请选择左侧的课程开始与 AI 助教对话'
      }])
      setInput('')
    }
  }, [nodeId])

  if (!nodeId) {
    return (
      <div className="flex flex-col h-full">
        <div className="text-center text-gray-500 py-8">
          请先选择课程开始学习
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-col h-full">
      {/* Message list */}
      <div
        ref={messagesEndRef}
        className="flex-1 bg-gray-50 rounded-lg border border-gray-200 p-3 overflow-y-auto space-y-2 mb-3"
        style={{ maxHeight: 'calc(100vh - 200px)' }}
      >
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`flex ${
              msg.role === 'user' ? 'justify-end' : 'justify-start'
            }`}
          >
            <div
              className={`max-w-sm rounded-lg p-2 ${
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
      <form onSubmit={handleSubmit} className="flex gap-2 px-2 pb-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="基于当前知识点提问..."
          disabled={isSending}
          className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-100"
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
