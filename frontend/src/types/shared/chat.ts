export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  id?: number | string // Unique ID for message tracking (used for streaming updates)
}

// For SSE streaming response from backend
interface SSEMessage {
  chunk: string
  done?: boolean
  error?: string
}

export type SSEResponse = SSEMessage | { done: true }
