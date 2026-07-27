"""Pydantic Schemas for Learning Engine API.

Generated from ORM models by TASK-06 for type-safe API contracts.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


# ==================== Project Schemas ====================

class LearningProjectCreate(BaseModel):
    """创建学习项目请求体"""
    title: str = Field(..., description="项目名称")
    topic: str = Field(..., description="主题领域")
    background: str = Field("", description="项目背景描述")
    target_audience: str = Field("初学者", description="目标受众")


class LearningProjectUpdate(BaseModel):
    """更新学习项目请求体"""
    title: Optional[str] = None
    topic: Optional[str] = None
    background: Optional[str] = None
    target_audience: Optional[str] = None


class LearningProjectResponse(BaseModel):
    """学习项目响应体"""
    id: int
    title: str
    topic: str
    background: str
    target_audience: str
    created_at: datetime

    class Config:
        orm_mode = True


class LearningProjectsResponse(BaseModel):
    """项目列表响应体"""
    projects: List[LearningProjectResponse]


# ==================== Node Content Types ====================

class PrerequisiteNode(BaseModel):
    """前置节点信息（用于前置知识展示）"""
    code: str
    title: str
    status: str


class NodeContent(BaseModel):
    """节点内容详细结构（用于工作台中栏显示）"""
    id: int
    project_id: int
    title: str
    code: str
    description: str
    stage: str  # base / strengthen / sprint
    status: str  # pending / learning / mastered / weak / skipped
    est_hours: float
    difficulty: int
    mastery: float
    prereqs: List[PrerequisiteNode]
    practice: Optional[str] = None
    note: Optional[str] = None
    resources: str  # markdown format


# ==================== Workbench Response Schema ====================

class CourseOption(BaseModel):
    """课程下拉选项（带阶段分组）"""
    display: str
    value: str


class WorkbenchCourseOption(BaseModel):
    """带阶段标题的课程选项"""
    category: str  # 阶段名称 (e.g., "🌱 基础")
    options: List[CourseOption]


class WorkbenchResponse(BaseModel):
    """工作台面完整状态响应（API 返回给前端）"""
    project: Optional["ProjectSummary"] = None
    courses: List[WorkbenchCourseOption]
    progress: Optional[str] = None  # HTML progress bar
    today_tasks: Optional[str] = None  # Markdown today's tasks
    env_status: Optional[str] = None
    current_node: Optional[NodeContent] = None
    chat_history: List[Dict[str, str]] = []  # [{"role": "user"|"assistant", "content": str}]


class ProjectSummary(BaseModel):
    """项目摘要"""
    id: int
    title: str
    topic: str


# ==================== Quiz & Attempt Schemas ====================

class QuizQuestionResponse(BaseModel):
    """测验题目响应"""
    id: int
    question: str
    options: List[str]
    correct_answer: int  # index of correct option
    explanation: str


class QuizAttemptCreate(BaseModel):
    """创建测验尝试请求"""
    node_id: int
    answers: List[int]  # answer indices
    time_spent_ms: int = 0


class QuizAttemptResponse(BaseModel):
    """测验尝试结果响应"""
    id: int
    node_id: int
    score: float
    max_score: int
    correct_count: int
    total_questions: int
    time_spent_ms: int
    feedback: str
    created_at: datetime

    class Config:
        orm_mode = True


class ChatMessage(BaseModel):
    """聊天消息格式"""
    role: str  # "user" or "assistant"
    content: str


# ==================== Review/FSRS Schemas ====================

class ReviewStats(BaseModel):
    """FSRS 复习统计"""
    due_count: int
    new_cards: int
    review_time_min: float


# ==================== Common Error Response ====================

class ErrorResponse(BaseModel):
    """统一错误响应格式"""
    error: str
    code: int = 500

    class Config:
        extra = "ignore"


# Forward reference for recursive definition
WorkbenchResponse.update_forward_refs()
