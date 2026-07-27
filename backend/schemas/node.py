"""Pydantic schemas for knowledge nodes.

These schemas are used for API request/response validation.
Generated from TASK-06.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict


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

    model_config = {"populate_by_name": True}


class WorkbenchCourseOption(BaseModel):
    """带阶段标题的课程选项（用于左侧下拉框）"""
    category: str  # 阶段名称 (e.g., "🌱 基础")
    options: List["CourseOption"]


class CourseOption(BaseModel):
    """课程单个选项"""
    display: str
    value: str

    model_config = {"allow_population_by_field_name": True}


class WorkbenchResponse(BaseModel):
    """工作台面完整状态响应（API 返回给前端）"""
    project: Optional["ProjectSummary"] = None
    courses: List[WorkbenchCourseOption]
    progress: Optional[str] = None  # HTML progress bar
    today_tasks: Optional[str] = None  # Markdown today's tasks
    env_status: Optional[str] = None
    current_node: Optional[NodeContent] = None
    chat_history: List[Dict[str, str]] = []  # [{"role": "user"|"assistant", "content": str}]

    model_config = {"populate_by_name": True}


class ProjectSummary(BaseModel):
    """项目摘要"""
    id: int
    title: str
    topic: str
