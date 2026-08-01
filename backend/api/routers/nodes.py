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
def update_node_status(node_id: int, payload: Optional[dict] = None,
                       stage: Optional[int] = None, status: Optional[str] = None,
                       db: Session = Depends(get_db)):
    """更新节点状态.

    支持两种传参方式（兼容前端 body 与旧 query）：
        - body: {"stage": 2} 或 {"status": "active"}
        - query: ?stage=2 或 ?status=active
    """
    # body 优先（前端经 patch() 发送 body）
    if payload is not None:
        if "stage" in payload:
            stage = payload.get("stage")
        if "status" in payload:
            status = payload.get("status")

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
def regenerate_node_content(node_id: int, force: bool = False, db: Session = Depends(get_db)):
    """重新生成节点教学内容（真实 AI 生成，P2-3 修复桩代码）."""
    from learning_ext.progress.study import generate_node_summary_to_db
    from learning_ext.db.models import LearningProject

    node = db.query(KnowledgeNode).get(node_id)
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")

    # 需要项目主题（topic）作为生成上下文
    project = db.query(LearningProject).get(node.project_id) if node.project_id else None
    topic = project.topic if project else (node.title or "")

    # 调真实 AI 生成并落库（force=True 强制重新生成）
    ok = generate_node_summary_to_db(node_id, topic, force=True)
    db.refresh(node)
    if not ok:
        raise HTTPException(
            status_code=500,
            detail="内容生成失败：请确认已配置 API Key、模型可用且能访问",
        )
    return {
        "success": True,
        "node_id": node.id,
        "content_length": len(node.description or ""),
        "message": "节点内容已重新生成",
    }


@router.put("/{node_id}/note")
def save_node_note(node_id: int, data: dict, db: Session = Depends(get_db)):
    node = db.query(KnowledgeNode).get(node_id)
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")
    node.content = data.get("content", node.content or "")
    db.commit()
    db.refresh(node)
    return {"success": True, "node_id": node.id, "message": "笔记已保存"}
