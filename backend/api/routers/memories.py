"""FSRS 间隔复习路由."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.deps import get_db
from backend.services import fsrs_service

router = APIRouter(prefix="/api/memories", tags=["memories"])

# ── 请求/响应模型 ─────────────────────────────────────────────


class ReviewRequest(BaseModel):
    rating: int  # 1=Again 2=Hard 3=Good 4=Easy


class MemoryCardResponse(BaseModel):
    card_id: int
    node_id: Optional[int] = None
    front: str = ""
    back: str = ""
    card_type: str = "basic"
    stability: float = 0.0
    difficulty: float = 0.0
    state: int = 0
    next_review: str = ""
    due_order: int = 0


class MemoryReviewResponse(BaseModel):
    success: bool = True
    card_id: int
    rating: int
    stability: float = 0.0
    difficulty: float = 0.0
    state: int = 0
    reps: int = 0
    last_review: Optional[str] = None
    next_review: Optional[str] = None
    review_interval_days: int = 0


class ReviewStatsResponse(BaseModel):
    due_count: int = 0
    total_cards: int = 0
    new_cards: int = 0
    learning_cards: int = 0
    review_cards: int = 0
    estimated_minutes: int = 0


class GenerateCardsRequest(BaseModel):
    node_id: int
    content: str = ""
    count: int = 5


# ── API 端点 ─────────────────────────────────────────────────


@router.get("/{project_id}/due", response_model=List[MemoryCardResponse])
def get_due_cards_handler(
    project_id: int,
    limit: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """获取指定项目的到期复习卡片。"""
    try:
        cards = fsrs_service.get_due_cards(
            project_id=project_id,
            limit=limit,
        )
        return cards
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取到期卡片失败: {str(e)}")


@router.get("/{project_id}/stats", response_model=ReviewStatsResponse)
def get_review_stats_handler(
    project_id: int,
    db: Session = Depends(get_db),
):
    """获取卡片复习统计。"""
    try:
        stats = fsrs_service.get_review_stats(project_id=project_id)
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取复习统计失败: {str(e)}")


@router.post("/card/{card_id}/review", response_model=MemoryReviewResponse)
def review_card_handler(
    card_id: int,
    request: ReviewRequest,
    db: Session = Depends(get_db),
):
    """提交卡片复习评分。

    评分含义:
    - 1 = Again (遗忘/完全不记得)
    - 2 = Hard (困难/部分记得)
    - 3 = Good (良好/完整记得)
    - 4 = Easy (简单/轻松回忆)
    """
    if request.rating not in (1, 2, 3, 4):
        raise HTTPException(
            status_code=400,
            detail="评分必须是 1-4: 1=Again(遗忘), 2=Hard(困难), 3=Good(良好), 4=Easy(简单)",
        )

    try:
        result = fsrs_service.review_card(
            card_id=card_id,
            rating=request.rating,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=f"FSRS 调度失败: {str(e)}")


@router.post("/generate-cards", response_model=List[MemoryCardResponse])
def generate_cards_handler(
    request: GenerateCardsRequest,
    db: Session = Depends(get_db),
):
    """AI 从知识点内容生成复习卡片。"""
    try:
        cards = fsrs_service.generate_cards(
            node_id=request.node_id,
            content=request.content,
            count=request.count,
        )
        return cards
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成卡片失败: {str(e)}")


@router.post("/card/{card_id}/suspend")
def toggle_card_suspend(card_id: int, suspended: bool = True, db: Session = Depends(get_db)):
    from learning_ext.db.models import Card
    card = db.query(Card).get(card_id)
    if not card:
        raise HTTPException(status_code=404, detail="卡片不存在")
    card.suspended = not card.suspended
    db.commit()
    db.refresh(card)
    return {"card_id": card.id, "suspended": card.suspended}


# ── 记忆提取（P0-2：extractor 写侧触发） ──────────────────────────


class MemoryExtractRequest(BaseModel):
    mode: str  # "feynman" | "summary"
    project_id: int
    node_id: int
    user_id: str = "default"


@router.post("/extract")
def extract_memories(request: MemoryExtractRequest):
    """从最近对话提取长期记忆（费曼完成/手动总结时前端触发）.

    Returns:
        {"extracted": N}
    """
    try:
        from learning_ext.db.engine import engine
        from learning_ext.memory.service import MemoryService
        from learning_ext.memory.provider import SQLiteMemoryProvider
        from learning_ext.memory.conversation import ConversationService
        from learning_ext.memory.extractor import (
            extract_from_feynman_finish,
            extract_summary,
        )

        svc = MemoryService(SQLiteMemoryProvider(engine))
        conv = ConversationService(engine)
        history = conv.resume_session(
            request.user_id, request.project_id, request.node_id, request.mode
        )

        if not history:
            return {"extracted": 0, "message": "暂无对话历史可提取"}

        if request.mode == "feynman":
            count = extract_from_feynman_finish(
                svc, request.user_id, history, node_title=f"node-{request.node_id}"
            )
        else:
            count = extract_summary(svc, request.user_id, history)

        return {"extracted": count}
    except Exception as e:
        logger = __import__("logging").getLogger(__name__)
        logger.warning("记忆提取失败: %s", e)
        raise HTTPException(status_code=500, detail=f"记忆提取失败: {str(e)}")
