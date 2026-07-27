"""Pydantic schemas for learning projects.

These schemas are used for API request/response validation.
Generated from TASK-06.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class LearningProjectCreate(BaseModel):
    """创建学习项目请求体"""
    title: str = Field(..., description="项目名称")
    topic: str = Field(..., description="主题领域")
    background: str = Field("", description="项目背景描述")
    target_audience: str = Field("初学者", description="目标受众")

    model_config = {"populate_by_name": True}


class LearningProjectUpdate(BaseModel):
    """更新学习项目请求体"""
    title: Optional[str] = Field(None, description="项目名称")
    topic: Optional[str] = Field(None, description="主题领域")
    background: Optional[str] = Field(None, description="项目背景描述")
    target_audience: Optional[str] = Field(None, description="目标受众")

    model_config = {"populate_by_name": True, "extra": "forbid"}


class LearningProjectResponse(BaseModel):
    """学习项目响应体（包含数据库字段）"""
    id: int
    title: str
    topic: str
    background: str
    target_audience: str
    created_at: datetime

    class Config:
        orm_mode = True
        allow_population_by_field_name = True


class LearningProjectsResponse(BaseModel):
    """项目列表响应体"""
    projects: List[LearningProjectResponse]
