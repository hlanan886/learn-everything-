"""Pydantic schemas for quizzes.

These schemas are used for API request/response validation.
Generated from TASK-06.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime


class QuizQuestionResponse(BaseModel):
    """测验题目响应"""
    id: int
    question: str
    options: List[str]
    correct_answer: int  # index of correct answer
    explanation: str

    model_config = {"populate_by_name": True}


class QuizAttemptCreate(BaseModel):
    """创建测验尝试请求体"""
    node_id: int = Field(..., description="知识点 ID")
    answers: List[int] = Field(..., description="答案索引列表")
    time_spent_ms: int = Field(0, description="耗时(毫秒)")

    model_config = {"populate_by_name": True, "extra": "forbid"}


class QuizAttemptResponse(BaseModel):
    """测验尝试结果响应体"""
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
        allow_population_by_field_name = True


class QuizSummary(BaseModel):
    """测验摘要统计"""
    total_attempts: int
    average_score: float
    recent_attempts: List[Dict[str, any]]
