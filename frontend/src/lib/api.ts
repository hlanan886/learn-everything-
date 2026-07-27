/**
 * API Service Layer for Learning Agent
 *
 * Type-safe Axios instance with error handling, interceptors, and utility methods.
 * Uses environment variables for base URL configuration.
 */

import axios, { AxiosError, AxiosResponse } from 'axios'

// API base URL - defaults to FastAPI backend in dev
const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000'

// Create Axios instance with default config
const api = axios.create({
  baseURL: API_BASE_URL,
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
      // The request was made and the server responded with a status code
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
// api.interceptors.request.use(config => {
//   const token = localStorage.getItem('auth_token')
//   if (token) {
//     config.headers.Authorization = `Bearer ${token}`
//   }
//   return config
// })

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
  async export(id: number): Promise<string> {
    // Returns raw text (not JSON)
    const res = await api.get(`/api/projects/${id}/export`, { responseType: 'text' })
    return res.data
  },
}

// FSRS/Review APIs
export const reviewApi = {
  /** Get review stats for a project */
  async getStats(projectId: number): Promise<ReviewStats> {
    return get(`/api/memories/stats/${projectId}`)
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
    const url = nodeId ? `/api/workbench/state/${projectId}?node_id=${nodeId}` : `/api/workbench/state/${projectId}`
    return get(url)
  },

  /** Set node status */
  async setNodeStatus(nodeId: number, status: 'pending' | 'learning' | 'mastered' | 'weak' | 'skipped'): Promise<NodeStatusUpdate> {
    return post(`/api/nodes/${nodeId}/status`, { status })
  },

  /** Add custom node */
  async addNode(projectId: number, title: string, options: Omit<KnowledgeNode, 'id' | 'project_id'>): Promise<KnowledgeNode> {
    return post(`/api/projects/${projectId}/nodes`, { title, ...options })
  },

  /** Regenerate node content */
  async regenerateNodeContent(nodeId: number): Promise<ContentGenerationResult> {
    return post(`/api/nodes/${nodeId}/regenerate`)
  }
}

// Dashboard APIs
export const dashboardApi = {
  /** Get overall dashboard metrics */
  async getMetrics(): Promise<DashboardMetrics> {
    return get('/api/dashboard/stats')
  }
}

// Type Definitions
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

export interface ContentGenerationResult {
  success: boolean
  node_id: number
  generated: boolean
  message: string
}

export interface WorkbenchState {
  project: { id: number; title: string; topic: string }
  courses: {
    all_nodes: Array<{ id: number; code: string; title: string; status: string }>
    dropdown_choices: Array<[string, string>] // [label, value]
    learnable: number[]
  }
  progress: { bar: string; text: string }
  today_tasks: string
  current?: { id: number; code: string; title: string; description: string }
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
