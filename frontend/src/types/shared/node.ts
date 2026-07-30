// shared-types/node.ts - 与后端 KnowledgeNode 模型对齐，前端使用 camelCase

export interface PrerequisiteNode {
  id: number;
  code: string;      // 如 "1.1"
  title: string;
  status: 'pending' | 'learning' | 'mastered' | 'weak' | 'skipped';
  mastery?: number;  // 掌握度百分比 0-100
}

export interface ResourceItem {
  id: number;
  title: string;
  url?: string;
  rtype: 'article' | 'video' | 'tool' | 'doc' | 'other';
  description?: string;
  tags?: string[];
}

/**
 * 工作区节点内容接口
 * 前端内部使用的完整形态，所有字段均为 camelCase
 */
export interface NodeContent {
  id: number;                     // 节点唯一 ID
  projectId: number;              // 所属项目 ID
  title: string;                  // 节点名称（对应后端 name）
  code: string;                   // 节点编号（如 "1.1"，后端暂缺则自动生成）
  description: string;            // 节点描述（对应后端 content）
  stage: 'base' | 'strengthen' | 'sprint'; // 学习阶段（1→base, 2→strengthen, 3→sprint）
  status: 'pending' | 'learning' | 'mastered' | 'weak' | 'skipped'; // 学习状态
  estHours: number;               // 预估学时（小时）
  difficulty: number;             // 难度等级 1-5
  mastery: number;                // 掌握度 0-100
  prereqs: PrerequisiteNode[];    // 前置知识节点列表
  practice: string;               // 实操练习内容（Markdown/纯文本）
  note: string;                   // 用户笔记
  resources: ResourceItem[];      // 参考资料列表
}

/**
 * 工作台简略响应类型
 */
export interface WorkbenchResponse {
  project: ProjectSummary | null;
  courses: any[];                 // 待补充课程结构
  progress: string | null;        // HTML 进度条字符串
  todayTasks: string | null;      // 今日任务 Markdown 文本
  envStatus: string | null;       // 环境状态
  currentNode: NodeContent | null;
  chatHistory: Array<{ role: 'user' | 'assistant'; content: string }>;
}

/**
 * 项目摘要（用于下拉选择器）
 */
export interface ProjectSummary {
  id: number;
  title: string;
  topic: string;
  progress?: number;              // 可选：项目综合进度
  status?: 'active' | 'paused' | 'completed'; // 可选：项目状态
}

/**
 * 测验题目接口
 */
export interface QuizQuestion {
  id: string;
  question: string;
  type: 'single' | 'multiple' | 'fill' | 'judge';
  options?: { label: string; value: string }[];
  correctAnswer: string | number[];
  timeLimit?: number;             // 秒
}

/**
 * 测验响应
 */
export interface QuizResponse {
  questions: QuizQuestion[];
  totalQuestions: number;
  generatedAt: string;            // ISO 时间戳
}
