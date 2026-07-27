"""Pydantic schemas for workbench state and related operations.

These schemas are used for API request/response validation.
Generated from TASK-06.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict


class WorkbenchNodeSelect(BaseModel):
    """选择节点请求（用于 API 调用）"""
    node_id: int = Field(..., description="知识点 ID")
    user_id: str = Field("default", description="用户 ID")

    model_config = {"populate_by_name": True}


class WorkbenchStateResponse(BaseModel):
    """工作台面状态响应（简化版，供前端使用）"""
    current_node_id: Optional[int] = None
    current_project_id: Optional[int] = None
    node_title: Optional[str] = None
    node_code: Optional[str] = None
    node_description: Optional[str] = None
    status: Optional[str] = None
    is_loading: bool = False

    model_config = {"populate_by_name": True}


class NodeStatusUpdate(BaseModel):
    """更新节点状态请求体"""
    node_id: int = Field(..., description="知识点 ID")
    status: str = Field(..., description="新状态: pending/learning/mastered/weak/skipped")
    user_id: str = Field("default", description="用户 ID")

    model_config = {"populate_by_name": True, "extra": "forbid"}


class NodeActionResponse(BaseModel):
    """节点操作响应体"""
    success: bool
    message: str
    data: Optional[Dict[str, any]] = None
