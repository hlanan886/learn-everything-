export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
}

// For SSE streaming response from backend
interface SSEMessage {
  chunk: string
  done?: boolean
  error?: string
}

export type SSEResponse = SSEMessage | { done: true }
