"""Knowledge Node API routes.

Handles basic CRUD operations for knowledge nodes.
This is TASK-06 - API Routes layer, only calls services without business logic.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any

from backend.deps import get_db
from backend.services import study_service
from backend.schemas import node


router = APIRouter(
    prefix="/nodes",
    tags=["nodes"],
    responses={404: {"description": "Not found"}},
)


@router.get("/{node_id}", response_model=node.NodeContent)
async def get_node(node_id: int, db: Session = Depends(get_db)):
    """获取单个节点的详细内容。

    Args:
        node_id: 知识点 ID

    Returns:
        NodeContent 包含节点的详细信息

    Raises:
        HTTPException: 节点不存在时返回 404
    """
    try:
        from backend.models.knowledge_node import KnowledgeNode
        node_obj = db.get(KnowledgeNode, node_id)
        if not node_obj:
            raise HTTPException(status_code=404, detail="节点不存在")

        # Convert ORM model to Pydantic schema
        return {
            "id": node_obj.id,
            "project_id": node_obj.project_id,
            "title": node_obj.title,
            "code": node_obj.code,
            "description": node_obj.description or "",
            "stage": node_obj.stage,
            "status": node_obj.status,
            "est_hours": node_obj.est_hours,
            "difficulty": node_obj.difficulty,
            "mastery": node_obj.mastery,
            "prereqs": [],  # Would need to query edges
            "practice": node_obj.practice,
            "note": node_obj.note,
            "resources": node_obj.resources or ""
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取节点失败: {str(e)}")


@router.post("/regenerate/{node_id}", response_model=Dict[str, Any]):
    """重新生成指定节点的教学内容。

    Args:
        node_id: 知识点 ID

    Returns:
        dict: 包含生成状态和消息的响应
    """
    # TODO: Implement node content regeneration via service call
    pass
