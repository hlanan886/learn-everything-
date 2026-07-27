// Global declaration for chat message type
declare global {
  interface ChatMessage {
    role: 'user' | 'assistant'
    content: string
  }
}

export {}
