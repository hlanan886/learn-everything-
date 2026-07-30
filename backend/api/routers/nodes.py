from __future__ import annotations

"""知识节点管理路由."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from learning_ext.db.models import KnowledgeNode
from backend.deps import get_db
from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/api/nodes", tags=["nodes"])

class NodeCreate(BaseModel):
    project_id: int
    name: str
    content: str
    stage: int = 1
    status: str = "active"

class NodeResponse(BaseModel):
    id: int
    project_id: int
    name: str
    content: str
    stage: int
    status: str
    mastery: float = 0.0

@router.post("/", response_model=NodeResponse)
def create_node(node: NodeCreate, db: Session = Depends(get_db)):
    """创建新节点."""
    existing = db.query(KnowledgeNode).filter(
        KnowledgeNode.project_id == node.project_id,
        KnowledgeNode.name == node.name
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"节点 '{node.name}' 已存在")

    new_node = KnowledgeNode(
        project_id=node.project_id,
        name=node.name,
        content=node.content,
        stage=node.stage,
        status=node.status
    )
    db.add(new_node)
    db.commit()
    db.refresh(new_node)
    return {
        "id": new_node.id,
        "project_id": new_node.project_id,
        "name": new_node.name,
        "content": new_node.content,
        "stage": new_node.stage,
        "status": new_node.status,
        "mastery": new_node.mastery
    }

@router.get("/{project_id}/nodes", response_model=List[NodeResponse])
def list_nodes(project_id: int, db: Session = Depends(get_db)):
    """列出项目的节点."""
    nodes = db.query(KnowledgeNode).filter(KnowledgeNode.project_id == project_id).all()
    return [{
        "id": n.id,
        "project_id": n.project_id,
        "name": n.name,
        "content": n.content[:200] + "..." if len(n.content) > 200 else n.content,
        "stage": n.stage,
        "status": n.status,
        "mastery": n.mastery
    } for n in nodes]

@router.patch("/{node_id}/status", response_model=NodeResponse)
def update_node_status(node_id: int, stage: Optional[int] = None, status: Optional[str] = None,
                       db: Session = Depends(get_db)):
    """更新节点状态."""
    node = db.query(KnowledgeNode).get(node_id)
    if not node or node.status != "active":
        raise HTTPException(status_code=404, detail="节点不存在或未激活")

    if stage is not None:
        node.stage = stage
    if status is not None:
        node.status = status

    db.commit()
    db.refresh(node)
    return {
        "id": node.id,
        "project_id": node.project_id,
        "name": node.name,
        "content": node.content,
        "stage": node.stage,
        "status": node.status,
        "mastery": node.mastery
    }



@router.post("/{node_id}/regenerate")
def regenerate_node_content(node_id: int, db: Session = Depends(get_db)):
    node = db.query(KnowledgeNode).get(node_id)
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")
    node.content = node.content or f"重新生成 {node.name} 的教学内容（待 AI 模型接入后自动填充）"
    db.commit()
    db.refresh(node)
    return {"success": True, "node_id": node.id, "message": "节点内容已标记为重新生成"}


@router.put("/{node_id}/note")
def save_node_note(node_id: int, data: dict, db: Session = Depends(get_db)):
    node = db.query(KnowledgeNode).get(node_id)
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")
    node.content = data.get("content", node.content or "")
    db.commit()
    db.refresh(node)
    return {"success": True, "node_id": node.id, "message": "笔记已保存"}
