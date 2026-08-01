/**
 * API Service Layer for Learning Agent
 *
 * Type-safe Axios instance with error handling, interceptors, and utility methods.
 * Uses environment variables for base URL configuration.
 */

import axios, { AxiosError, AxiosResponse } from 'axios'

// ── API Base URL Configuration ────────────────────────────────────────
// Priority: 1. NEXT_PUBLIC_API_BASE_URL env var > 2. Warn & fallback (dev only)
const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || ''

// 在开发模式下，如果没有配置明确的 API 基地址，发出明确警告
if (!API_BASE_URL && process.env.NODE_ENV === 'development') {
  console.warn(
    '[API Warning] NEXT_PUBLIC_API_BASE_URL 未配置！\n' +
    '请在 .env.local 文件中设置：\n' +
    '  NEXT_PUBLIC_API_BASE_URL=http://localhost:8000\n\n' +
    '系统将使用默认回退地址 http://localhost:8000，但此配置仅适用于开发环境。\n' +
    '生产环境中请始终通过环境变量明确指定 API 地址。'
  )
}

// 走 Next.js 代理 /api/* → localhost:8000/api/*
const baseURL = API_BASE_URL
  ? `${API_BASE_URL.replace(/\/+$/, '')}/`
  : ''

// Create Axios instance with default config
const api = axios.create({
  baseURL: baseURL,
  timeout: 30000, // 30 seconds timeout
  headers: {
    'Content-Type': 'application/json',
  },
})

// ========== Response Interceptor =========
api.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error: AxiosError) => {
    // Handle HTTP errors uniformly
    if (error.response) {
      // The request was made but the server responded with a status code
      // that falls out of the range of 2xx
      console.error('API Error:', error.response.status, error.response.data)

      // Handle specific error codes
      switch (error.response.status) {
        case 401:
          // Unauthorized - could redirect to login
          break
        case 403:
          // Forbidden
          break
        case 404:
          // Not found
          break
        case 429:
          // Rate limited
          break
        default:
          break
      }
    } else if (error.request) {
      // The request was made but no response was received
      console.error('Network Error:', error.message)
    } else {
      // Something happened in setting up the request
      console.error('Request Error:', error.message)
    }

    return Promise.reject(error)
  }
)

// ========== Request Interceptor (for auth token) =========
api.interceptors.request.use(config => {
  // Use localStorage auth token if available, fallback to default for single-user mode
  const token = localStorage.getItem('auth_token') || 'default-user'
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// ========== Type-Safe Wrapper Functions =========

/**
 * Generic GET request
 */
export function get<T>(url: string): Promise<T> {
  return api.get(url).then(res => res.data)
}

/**
 * Generic POST request
 */
export function post<T, D = unknown>(url: string, data: D): Promise<T> {
  return api.post(url, data).then(res => res.data)
}

/**
 * Generic PUT request
 */
export function put<T, D = unknown>(url: string, data: D): Promise<T> {
  return api.put(url, data).then(res => res.data)
}

/**
 * Generic DELETE request
 */
export function del<T>(url: string): Promise<T> {
  return api.delete(url).then(res => res.data)
}

/**
 * Generic PATCH request
 */
export function patch<T, D = unknown>(url: string, data: D): Promise<T> {
  return api.patch(url, data).then(res => res.data)
}

// ========== Domain-Specific API Methods =========

// Project APIs
export const projectApi = {
  /** Get all projects */
  async getAll(): Promise<Project[]> {
    return get('/api/projects')
  },

  /** Get project by ID */
  async getById(id: number): Promise<Project> {
    return get(`/api/projects/${id}`)
  },

  /** Create new project with roadmap */
  async createWithRoadmap(roadmap: ProjectCreateWithRoadmap): Promise<Project> {
    return post('/api/projects', roadmap)
  },

  /** Update project info */
  async update(id: number, updates: Partial<Project>): Promise<Project> {
    return put(`/api/projects/${id}`, updates)
  },

  /** Delete project */
  async delete(id: number): Promise<void> {
    return del(`/api/projects/${id}`)
  },

  /** Get roadmap for project */
  async getRoadmap(id: number): Promise<Roadmap> {
    return get(`/api/projects/${id}/roadmap`)
  },

  /** Export roadmap as JSON */
  async exportRoadmap(id: number): Promise<string> {
    // Returns raw text (not JSON)
    const res = await api.get(`/api/projects/${id}/export`, { responseType: 'text' })
    return res.data
  },
}

// FSRS/Review APIs
export const reviewApi = {
  /** Get review stats for a project */
  async getStats(projectId: number): Promise<ReviewStats> {
    const res = await get<{success: boolean; data: ReviewStats}>(`/api/memories/stats/${projectId}`)
    return res.data
  },

  /** Get due cards for a project */
  async getDueCards(projectId: number, limit: number = 50): Promise<Card[]> {
    return get(`/api/memories/due/${projectId}?limit=${limit}`)
  },

  /** Review a card (record rating) */
  async reviewCard(cardId: number, rating: 1 | 2 | 3 | 4): Promise<ReviewResult> {
    return post(`/api/memories/card/${cardId}/review`, { rating })
  },

  /** Generate cards from node content */
  async generateCardsFromNode(nodeId: number, content: string, count: number = 5): Promise<Card[]> {
    return post('/api/memories/generate-cards', { nodeId, content, count })
  },

  /** Toggle card suspension */
  async toggleSuspend(cardId: number, suspended: boolean): Promise<CardUpdate> {
    return post(`/api/memories/card/${cardId}/suspend`, { suspended })
  }
}

// Workbench APIs
export const workbenchApi = {
  /** Load workbench state for a project */
  async loadState(projectId: number, nodeId?: number): Promise<WorkbenchState> {
    const url = `/api/study/${projectId}/workbench`
    return get(url)
  },

  /** Set node status */
  async setNodeStatus(nodeId: number, status: 'pending' | 'learning' | 'mastered' | 'weak' | 'skipped'): Promise<NodeStatusUpdate> {
    return patch(`/api/nodes/${nodeId}/status`, { status: status })
  },

  /** Add custom node */
  async addNode(projectId: number, title: string, options: Omit<KnowledgeNode, 'id' | 'project_id' | 'title'>): Promise<KnowledgeNode> {
    return post(`/api/projects/${projectId}/nodes`, { title, ...options })
  },

  /** Regenerate node content */
  async regenerateNodeContent(nodeId: number): Promise<ContentGenerationResult> {
    return post(`/api/nodes/${nodeId}/regenerate`, {})
  }
}

// Dashboard APIs
export const dashboardApi = {
  /** Get overall dashboard metrics */
  async getMetrics(): Promise<DashboardMetrics> {
    return get('/api/dashboard/stats')
  }
}

// ========== Mock Data Service (for offline/demo mode) =========

// Default sample data when backend is not available
const MOCK_DATA = {
  projects: [
    { id: 1, user_id: 'user_1', title: '人工智能入门', topic: 'AI基础', background: '零基础学习AI', goal: '掌握AI基本概念', weekly_hours: 10, status: 'active', created_at: '2024-01-01T00:00:00Z', updated_at: null, progress: { total: 20, done: 5, pct: 25 } },
    { id: 2, user_id: 'user_1', title: 'Python编程进阶', topic: 'Python开发', background: '已有基础', goal: '精通Python高级特性', weekly_hours: 15, status: 'active', created_at: '2024-02-01T00:00:00Z', updated_at: null, progress: { total: 15, done: 8, pct: 53 } },
  ],
  nodes: [
    { id: 1, projectId: 1, title: 'Hello World', code: 'HW001', description: '第一个程序', stage: 'base', status: 'pending', estHours: 2, difficulty: 1, mastery: 0, prereqs: [], practice: null, note: '', resources: '' },
    { id: 2, projectId: 1, title: '变量与数据类型', code: 'VST001', description: '基本数据类型', stage: 'base', status: 'learning', estHours: 3, difficulty: 2, mastery: 0, prereqs: [], practice: '', note: '', resources: '' },
    { id: 3, projectId: 1, title: '函数基础', code: 'FUNC001', description: '函数定义与调用', stage: 'base', status: 'pending', estHours: 4, difficulty: 2, mastery: 0, prereqs: ['VST001'], practice: '', note: '', resources: '' },
    { id: 4, projectId: 1, title: '面向对象', code: 'OOP001', description: '类与对象', stage: 'strengthen', status: 'skipped', estHours: 6, difficulty: 4, mastery: 0, prereqs: ['FUNC001'], practice: '', note: '', resources: '' },
  ],
  workbenchStates: {
    '1-1': {
      project: { id: 1, title: '人工智能入门', topic: 'AI基础' },
      courses: {
        all_nodes: [{ id: 1, code: 'HW001', title: 'Hello World', status: 'pending' }, { id: 2, code: 'VST001', title: '变量与数据类型', status: 'learning' }],
        dropdown_choices: [['HW001 Hello World', '1'], ['VST001 变量与数据类型', '2']],
        learnable: [1]
      },
      progress: { bar: '<div class="progress-bar" style="width: 25%">25%</div>', text: '已完成 5/20 个节点' },
      today_tasks: '- 完成变量与数据类型练习\n- 复习基础概念',
      current: { id: 1, code: 'HW001', title: 'Hello World', description: '第一个程序' }
    }
  },
  quizQuestions: [
    {
      id: 1,
      question: '在 Python 中，以下哪个是定义函数的正确关键字？',
      options: ['function', 'def', 'func', 'define'],
      correct_answer: 1,
      explanation: 'Python 使用 def 关键字定义函数，这是 Python 语法的基础。'
    },
    {
      id: 2,
      question: '以下哪种数据结构是可变（mutable）的？',
      options: ['字符串 (str)', '元组 (tuple)', '列表 (list)', '整数 (int)'],
      correct_answer: 2,
      explanation: '列表 (list) 是可变的，可以增删改元素；而字符串、元组和整数都是不可变的。'
    },
    {
      id: 3,
      question: '什么是"技术债务"？',
      options: ['向银行借款学习技术', '因采用短期方案而积累的额外重构成本', '购买技术书籍的费用', '技术人员的工资支出'],
      correct_answer: 1,
      explanation: '技术债务指的是为了快速交付而采用不理想的方案，导致未来需要额外时间重构或修复。'
    },
    {
      id: 4,
      question: 'Git 中用于切换到已有分支的命令是？',
      options: ['git branch', 'git switch', 'git checkout', 'B 和 C 都对'],
      correct_answer: 3,
      explanation: 'git checkout <branch> 和 git switch <branch> 都可以切换分支。switch 是 Git 2.23 引入的更语义化的命令。'
    },
    {
      id: 5,
      question: 'RESTful API 中，更新资源通常使用哪个 HTTP 方法？',
      options: ['GET', 'POST', 'PUT', 'DELETE'],
      correct_answer: 2,
      explanation: 'PUT 方法用于更新/替换已有资源，POST 用于创建新资源，GET 用于读取，DELETE 用于删除。'
    }
  ],
  reviewStats: {
    due_count: 8,
    total_cards: 47,
    new_cards: 5,
    learning_cards: 3,
    review_cards: 39,
    estimated_minutes: 16
  }
}

// Match WorkbenchResponse from shared types for compatibility
// 与后端 /api/study/{pid}/workbench 真实返回对齐（camelCase）
export interface WorkbenchState {
  project: { id: number; title: string; topic: string } | null
  courses: {
    all_nodes: Array<{ id: number; code: string; title: string; status: string }>
    dropdown_choices: [string, string][]
    learnable: number[]
  } | any[]
  progress: { bar: string; text: string } | string | null
  todayTasks?: string | null
  today_tasks?: string | null
  currentNode?: any
  current?: { id: number; code: string; title: string; description: string }
  envStatus?: string | null
  chatHistory?: Array<{ role: string; content: string }>
  _note?: string
}

// ========== Quiz & Shared Types =========

export interface QuizQuestionResponse {
  id: number
  question: string
  options: string[]
  correct_answer: number
  explanation: string
}

export interface QuizAttemptResponse {
  id: number
  node_id: number
  score: number
  max_score: number
  correct_count: number
  total_questions: number
  time_spent_ms: number
  feedback: string
  created_at: string
}

// ========== Safe API layer with mock fallback =========

export const safeApi = {
  async getProjects() {
    return await projectApi.getAll()
  },

  async getNodesForProject(projectId: number): Promise<any[]> {
    try {
      const data = await get<any[]>('/api/nodes/' + projectId + '/nodes')
      if (data && data.length > 0) return data
    } catch (err) { }
    return []
  },

  async loadWorkbenchState(projectId: number, nodeId?: number) {
    return await workbenchApi.loadState(projectId, nodeId)
  },

  async updateNodeStatus(nodeId: number, status: string) {
    return await workbenchApi.setNodeStatus(nodeId, status as any)
  },

  async saveNodeNote(nodeId: number, content: string) {
    return await fetch(`/api/nodes/${nodeId}/note`, { method: 'PUT', headers: {'Content-Type':'application/json'}, body: JSON.stringify({content}) }).then(r => r.json())
  },

  // ===== Quiz APIs =====
  async getQuizQuestions(nodeId: number): Promise<QuizQuestionResponse[]> {
    return await get<QuizQuestionResponse[]>(`/api/quiz/node/${nodeId}`)
  },

  async submitQuizAttempt(nodeId: number, data: any): Promise<QuizAttemptResponse> {
    return await post<QuizAttemptResponse>(`/api/quiz/attempt/${nodeId}`, data)
  },

  async getQuizHistory(nodeId: number): Promise<QuizAttemptResponse[]> {
    return await get<QuizAttemptResponse[]>(`/api/quiz/history/${nodeId}?limit=5`)
  },

  // ===== Review APIs =====
  async getReviewStats(projectId: number): Promise<ReviewStats> {
    return await reviewApi.getStats(projectId)
  },

  async getDueCards(projectId: number, limit: number = 50): Promise<Card[]> {
    return await reviewApi.getDueCards(projectId, limit)
  }
}

// ========== Type Definitions =========

export interface Project {
  id: number
  user_id: string
  title: string
  topic: string
  background: string
  goal: string
  weekly_hours: number
  status: 'active' | 'paused' | 'completed' | 'archived'
  created_at: string
  updated_at: string | null
  progress: {
    total: number
    done: number
    pct: number
  }
}

export interface ProjectCreateWithRoadmap {
  title: string
  topic: string
  background: string
  goal: string
  weekly_hours: number
  roadmap: Roadmap
}

interface Roadmap {
  summary: string
  stages: Array<{ stage: string; goal: string }>
  nodes: Array<{
    code: string
    title: string
    description: string
    stage: string
    est_hours: number
    difficulty: number
    prerequisites: string[]
    mastery?: number
    status?: string
  }>
}

export interface Card {
  id: number
  node_id: number | null
  project_id: number | null
  front: string
  back: string
  card_type: string
  stability: number
  difficulty: number
  state: number
  step: number
  reps: number
  last_review: string | null
  next_review: string
  due_order: number
  suspended: boolean
}

export interface ReviewStats {
  due_count: number
  total_cards: number
  new_cards: number
  learning_cards: number
  review_cards: number
  estimated_minutes: number
}

export interface ReviewResult {
  success: boolean
  card_id: number
  rating: number
  stability: number
  difficulty: number
  next_review: string | null
}

export interface NodeStatusUpdate {
  success: boolean
  node_id: number
  old_status: string
  new_status: string
}

export interface CardUpdate {
  card_id: number
  suspended: boolean
}

export interface KnowledgeNode {
  id: number
  project_id: number
  title: string
  code: string
  description: string
  stage: 'base' | 'strengthen' | 'sprint'
  est_hours: number
  difficulty: number
  prereqs: string[]
  mastery?: number
  status?: string
}

export interface ContentGenerationResult {
  success: boolean
  node_id: number
  generated: boolean
  message: string
}

export interface DashboardMetrics {
  total_projects: number
  total_nodes: number
  due_cards_today: number
  recent_projects: Array<{ id: number; title: string }>
}

// Error types
export class ApiError extends Error {
  constructor(public readonly status?: number, public readonly data?: any) {
    super(`API Error: ${status ? status : 'Unknown'}`)
    this.name = 'ApiError'
  }
}

// ========== Study API: 学习路线生成 =========
export const studyApi = {
  async generateRoadmap(projectId: number, topic: string, background: string = '', goal: string = '', weeklyHours: number = 10): Promise<any> {
    return post(`/api/study/${projectId}/roadmap`, { topic, background, goal, weekly_hours: weeklyHours })
  },
  async getDueCards(projectId: number): Promise<any[]> {
    return post(`/api/study/${projectId}/memories/due`, {})
  },
  async generateQuiz(nodeId: number): Promise<any> {
    return post(`/api/study/${nodeId}/quiz`, {})
  },
};

// ========== Config API: LLM 配置同步 =========
export const configApi = {
  async saveLlmConfig(cfg: { api_key?: string; base_url?: string; chat_model?: string; embed_model?: string }): Promise<{ success: boolean; configured: boolean; message: string }> {
    return post('/api/config/llm', cfg)
  },
  async getLlmStatus(): Promise<{ configured: boolean; base_url?: string; chat_model?: string; embed_model?: string; key_masked?: string }> {
    return get('/api/config/llm/status')
  },
  async clearLlmConfig(): Promise<{ success: boolean; configured: boolean }> {
    return post('/api/config/llm/clear', {})
  },
};

// ========== Chat API: AI 对话（含 SSE 流式） =========
export interface ChatSendResult {
  reply: string
  mode: string
  sources?: Array<{ index: number; file_name: string; highlight: string; snippet: string }>
}

export const chatApi = {
  async sendMessage(projectId: number, nodeId: number, message: string, mode: string = 'chat', history: Array<{ role: string; content: string }> = []): Promise<ChatSendResult> {
    return post<ChatSendResult>('/api/chat/', { project_id: projectId, node_id: nodeId, message, mode, history })
  },
  async extractMemories(mode: 'feynman' | 'summary', projectId: number, nodeId: number): Promise<{ extracted: number }> {
    return post('/api/memories/extract', { mode, project_id: projectId, node_id: nodeId })
  },
};

// ========== RAG API: 资料库 =========
export interface RagFileInfo {
  file_name: string
  file_type: string
  chunk_count: number
  uploaded_at: string
}

export interface RagSearchResult {
  page_content: string
  metadata: Record<string, any>
  highlight: string
  relevance_score: number
}

export const ragApi = {
  async uploadFile(file: File): Promise<{ success: boolean; message: string }> {
    // 注意：上传必须用 FormData + 让 axios 自动设置 multipart 头
    // （api 实例默认 Content-Type: application/json，直接传 FormData 会被覆盖）
    const fd = new FormData()
    fd.append('file', file)
    const resp = await api.post('/api/rag/upload/file', fd)
    return resp.data
  },
  async search(query: string, top_k = 3, file_type?: string, source?: string): Promise<RagSearchResult[]> {
    return post<RagSearchResult[]>('/api/rag/search', { query, top_k, file_type, source })
  },
  async getStatus(): Promise<{ doc_count: number }> {
    return get('/api/rag/status')
  },
  async getFiles(): Promise<RagFileInfo[]> {
    return get<RagFileInfo[]>('/api/rag/files')
  },
  async resetIndex(): Promise<{ success: boolean }> {
    return post('/api/rag/reset', {})
  },
};
