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
        "nodes": [{"id": n.id, "name": n.name, "code": n.code, "stage": n.stage,
                    "status": n.status, "content": n.content[:200] if n.content else ""} for n in nodes],
        "generated_at": datetime.utcnow().isoformat()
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
