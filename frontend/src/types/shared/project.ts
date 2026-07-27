// shared-types/project.ts (copied to frontend types)
// Generated from backend/schemas/project.py by TASK-06
// Do not modify manually - sync with backend schemas

export interface LearningProjectCreate {
  title: string;
  topic: string;
  background: string;
  targetAudience: string;
}

export interface LearningProjectUpdate {
  title?: string;
  topic?: string;
  background?: string;
  targetAudience?: string;
}

export interface LearningProjectResponse {
  id: number;
  title: string;
  topic: string;
  background: string;
  targetAudience: string;
  createdAt: string; // ISO date string
}

export interface LearningProjectsResponse {
  projects: LearningProjectResponse[];
}
