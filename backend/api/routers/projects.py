from __future__ import annotations

"""项目管理路由 - FastAPI CRUD 接口."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from learning_ext.db.models import LearningProject
from backend.deps import get_db
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/api/projects", tags=["projects"])

class ProjectCreate(BaseModel):
    title: str
    background: str = ""
    topic: str
    goal: str = ""
    weekly_hours: float = 10.0

class ProjectResponse(BaseModel):
    id: int
    title: str
    background: str
    topic: str
    goal: str
    created_at: str

@router.post("", response_model=ProjectResponse)
def create_project(project: ProjectCreate, db: Session = Depends(get_db)):
    """创建新项目."""
    new_project = LearningProject(
        user_id="default",
        title=project.title,
        background=project.background,
        topic=project.topic,
        goal=project.goal,
        weekly_hours=project.weekly_hours
    )
    db.add(new_project)
    db.commit()
    db.refresh(new_project)
    return {
        "id": new_project.id,
        "title": new_project.title,
        "background": new_project.background,
        "topic": new_project.topic,
        "goal": new_project.goal,
        "created_at": new_project.created_at.isoformat() if new_project.created_at else datetime.utcnow().isoformat()
    }

@router.get("", response_model=List[ProjectResponse])
def list_projects(db: Session = Depends(get_db)):
    """列出所有项目."""
    projects = db.query(LearningProject).all()
    return [{
        "id": p.id,
        "title": p.title,
        "background": p.background,
        "topic": p.topic,
        "goal": p.goal,
        "created_at": p.created_at.isoformat() if p.created_at else ""
    } for p in projects]

@router.get("/{project_id}")
def get_project(project_id: int, db: Session = Depends(get_db)):
    """获取项目详情."""
    project = db.query(LearningProject).get(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    return {
        "id": project.id,
        "title": project.title,
        "background": project.background,
        "topic": project.topic,
        "goal": project.goal,
        "created_at": project.created_at.isoformat() if project.created_at else ""
    }


@router.put("/{project_id}")
def update_project(project_id: int, project: ProjectCreate, db: Session = Depends(get_db)):
    existing = db.query(LearningProject).get(project_id)
    if not existing:
        raise HTTPException(status_code=404, detail="项目不存在")
    existing.title = project.title
    existing.background = project.background
    existing.topic = project.topic
    existing.goal = project.goal or ""
    existing.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(existing)
    return {"id": existing.id, "title": existing.title, "background": existing.background,
            "topic": existing.topic, "goal": existing.goal, "created_at": existing.created_at.isoformat() if existing.created_at else ""}

@router.delete("/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_db)):
    existing = db.query(LearningProject).get(project_id)
    if not existing:
        raise HTTPException(status_code=404, detail="项目不存在")
    db.delete(existing)
    db.commit()
    return {"success": True, "message": f"项目 {project_id} 已删除"}

@router.get("/{project_id}/roadmap")
def get_project_roadmap(project_id: int, db: Session = Depends(get_db)):
    from learning_ext.db.models import KnowledgeNode
    nodes = db.query(KnowledgeNode).filter(KnowledgeNode.project_id == project_id).all()
    return {
        "project_id": project_id,
        "nodes": [{"id": n.id, "name": n.title, "code": n.code, "stage": n.stage,
                    "status": n.status, "content": (n.content or n.description or "")[:200]} for n in nodes],
        "generated_at": datetime.utcnow().isoformat()
    }


class RoadmapReplaceRequest(BaseModel):
    roadmap: dict


@router.put("/{project_id}/roadmap")
def replace_project_roadmap_handler(
    project_id: int,
    request: RoadmapReplaceRequest,
    force: bool = False,
    db: Session = Depends(get_db),
):
    """覆盖项目路线，带质量确认门.

    先用 _check_roadmap_quality 审计（免费，不花 LLM token）：
    - score < 60（"需要重构"）→ 400 拒绝替换，返回 problems
    - score >= 60 → 调 replace_project_roadmap 真正替换（会清空该项目的学习数据）
    ?force=1 可跳过质量闸（仅开发调试用）

    注意：replace_project_roadmap 内部使用 SQLModel Session API（.exec/.add），
    而 get_db() 返回 SQLAlchemy Session（.query）。这里为替换操作单独开一个
    SQLModel Session，避免 Session 类型不匹配。
    """
    from sqlmodel import Session as SQLModelSession
    from learning_ext.db.engine import engine
    from learning_ext.path_generator.service import (
        _check_roadmap_quality,
        replace_project_roadmap,
    )

    # 项目存在性检查（用 SQLModel Session 保持一致）
    with SQLModelSession(engine) as sm_db:
        project = sm_db.get(LearningProject, project_id)
        if not project:
            raise HTTPException(status_code=404, detail="项目不存在")

        roadmap = request.roadmap
        audit = _check_roadmap_quality(roadmap, project.topic)

        # 质量门：score < 80（非"可以使用"）拒绝替换，避免劣质路线清空学习数据
        # 注：_check_roadmap_quality 每个问题只扣 10 分，最低 60（"需要小修"），
        # 故阈值取 80 才能拦住明显不合格的路线（节点过少/缺实践/缺阶段等）
        if not force and audit.get("score", 0) < 80:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "路线质量不足，已拒绝替换（避免清空学习数据）",
                    "audit": audit,
                },
            )

        # 真正替换（会清空该项目的学习数据/记忆/对话）
        replaced = replace_project_roadmap(sm_db, project_id, roadmap)
        return {
            "success": True,
            "audit": audit,
            "replaced": {
                "id": replaced.id,
                "title": replaced.title,
                "updated_at": datetime.utcnow().isoformat(),
            },
        }

@router.get("/{project_id}/export")
def export_project_roadmap(project_id: int, db: Session = Depends(get_db)):
    from learning_ext.db.models import KnowledgeNode
    project = db.query(LearningProject).get(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    nodes = db.query(KnowledgeNode).filter(KnowledgeNode.project_id == project_id).all()
    return {
        "project": {"id": project.id, "title": project.title, "topic": project.topic, "goal": project.goal},
        "nodes": [{"code": n.code, "name": n.name, "content": n.content, "stage": n.stage, "status": n.status} for n in nodes]
    }
