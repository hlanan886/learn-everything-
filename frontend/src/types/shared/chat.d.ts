// Global declaration for chat message type
declare global {
  interface ChatMessage {
    role: 'user' | 'assistant'
    content: string
    id?: number | string // Unique ID for message tracking (used for streaming updates)
  }
}

export {}
