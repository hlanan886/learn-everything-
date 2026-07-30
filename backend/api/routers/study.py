from __future__ import annotations
"""工作台和路线路由."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime
import logging
from backend.services.study_service import StudyService
from backend.deps import get_db
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/study", tags=["study"])
class RoadmapRequest(BaseModel):
    topic: str
    background: str = ""
    goal: str = ""
    weekly_hours: float = 10.0
class RoadmapResponse(BaseModel):
    roadmap: list
    generated_at: str
@router.post("/{project_id}/roadmap", response_model=RoadmapResponse)
async def generate_roadmap(project_id: int, request: RoadmapRequest, db: Session = Depends(get_db)):
    try:
        result = await StudyService.generate_roadmap(
            project_id=project_id, topic=request.topic, background=request.background,
            goal=request.goal, weekly_hours=request.weekly_hours)
        return {"roadmap": result, "generated_at": datetime.utcnow().isoformat()}
    except Exception as e:
        logger.error(f"路线生成失败: {e}")
        raise HTTPException(status_code=500, detail="路线生成失败")
@router.get("/{project_id}/workbench")
async def get_workbench(project_id: int):
    try:
        return await StudyService.get_workbench_state(project_id)
    except Exception as e:
        # learning_ext 底层异常，返回基本状态结构（前端有 mock 降级）
        return {
            "project": None, "courses": [], "progress": None,
            "todayTasks": None, "envStatus": None, "currentNode": None,
            "chatHistory": [],
            "_note": "workbench state unavailable, frontend will use mock"
        }
@router.post("/{project_id}/memories/due")
async def get_due_memories(project_id: int):
    try:
        return await StudyService.get_due_cards(project_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail="获取复习卡片失败")
@router.post("/{node_id}/quiz")
async def generate_node_quiz(node_id: int):
    try:
        return await StudyService.generate_quiz(node_id=node_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail="测验生成失败")