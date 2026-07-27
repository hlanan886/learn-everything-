export class ChatClient {
  private eventSource: EventSource | null = null;
  private nodeId?: number;
  private messageCallback?: (chunk: string) => void;
  private doneCallback?: () => void;

  constructor() {}

  start(nodeId: number, message: string): void {
    this.stop(); // Stop any existing connection
    
    this.nodeId = nodeId;
    
    // Create SSE URL
    const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';
    const url = `${baseUrl}/api/chat/stream/${nodeId}?query=${encodeURIComponent(message)}`;
    
    // Create EventSource
    this.eventSource = new EventSource(url);
    
    this.eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        
        // Check for DONE marker
        if (data.done) {
          this.stop();
          if (this.doneCallback) this.doneCallback();
          return;
        }
        
        // Stream a chunk of text
        if (this.messageCallback) {
          this.messageCallback(data.chunk || '');
        }
      } catch (e) {
        console.error('Error parsing SSE message:', e);
      }
    };
    
    this.eventSource.onerror = (error) => {
      console.error('SSE error:', error);
      this.stop();
    };
  }

  stop(): void {
    if (this.eventSource) {
      this.eventSource.close();
      this.eventSource = null;
    }
    this.nodeId = undefined;
  }

  setMessageCallback(callback: (chunk: string) => void): void {
    this.messageCallback = callback;
  }

  setDoneCallback(callback: () => void): void {
    this.doneCallback = callback;
  }
}
