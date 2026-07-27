// shared-types/node.ts (copied to frontend types)
// Generated from backend/schemas/node.py by TASK-06
// Do not modify manually - sync with backend schemas

export interface PrerequisiteNode {
  code: string;
  title: string;
  status: string;
}

export interface NodeContent {
  id: number;
  projectId: number;
  title: string;
  code: string;
  description: string;
  stage: 'base' | 'strengthen' | 'sprint';
  status: 'pending' | 'learning' | 'mastered' | 'weak' | 'skipped';
  estHours: number;
  difficulty: number;
  mastery: number;
  prereqs: PrerequisiteNode[];
  practice: string | null;
  note: string | null;
  resources: string; // Markdown format
}

export interface CourseOption {
  display: string;
  value: string;
}

export interface WorkbenchCourseOption {
  category: string; // Stage name like "🌱 基础"
  options: CourseOption[];
}

export interface WorkbenchResponse {
  project: ProjectSummary | null;
  courses: WorkbenchCourseOption[];
  progress: string | null; // HTML progress bar
  todayTasks: string | null; // Markdown today's tasks
  envStatus: string | null;
  currentNode: NodeContent | null;
  chatHistory: Array<{ role: 'user' | 'assistant'; content: string }>;
}

export interface ProjectSummary {
  id: number;
  title: string;
  topic: string;
}
