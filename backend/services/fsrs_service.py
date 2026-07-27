"""FSRS 间隔重复复习服务层 - FastAPI 生产就绪版.

本模块提供干净、类型安全的接口，供 FastAPI endpoint 调用。
所有业务逻辑完全解耦，不依赖任何 UI 框架（Gradio/Kotaemon）。

设计原则：
1. 纯函数风格：输入明确，输出 predictable
2. Session 注入：接受 SQLAlchemy Session，便于测试和 DI
3. 错误处理：抛出清晰的 HTTP 友好异常
4. 类型提示：全函数签名都有 Type Hints
5. 日志记录：结构化日志用于生产监控
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

from sqlalchemy.orm import Session
from sqlmodel import select

from learning_ext.db.models import Card, ReviewLog, KnowledgeNode
from learning_ext.fsnsreview import (
    RATING_AGAIN,
    RATING_EASY,
    RATING_GOOD,
    RATING_HARD,
)
from learning_ext.fsnsreview.service import (
    get_due_cards as _get_due_cards_raw,
    get_review_stats as _get_review_stats_raw,
    review_card as _review_card_raw,
    generate_cards_from_node as _generate_cards_from_node_raw,
    _OUR_NEW,
)

logger = logging.getLogger(__name__)


# ============================================================================
# Constants & Utilities
# ============================================================================

_VALID_RATINGS = (RATING_AGAIN, RATING_EASY, RATING_GOOD, RATING_HARD)
FSRS_STATE_MAP = {0: 1, 1: 1, 2: 2, 3: 3}  # Our state -> FSRS state


def _validate_rating(rating: int) -> None:
    """验证评分的有效性."""
    if rating not in _VALID_RATINGS:
        raise ValueError(
            f"无效评分 {rating}, 必须是 1-4 (Again/Hard/Good/Easy)"
        )


def _card_to_dict(db_card: Card) -> Dict[str, Any]:
    """将 Card ORM 对象转换为字典."""
    return {
        "id": db_card.id or 0,
        "node_id": db_card.node_id,
        "project_id": db_card.project_id,
        "front": db_card.front or "",
        "back": db_card.back or "",
        "card_type": db_card.card_type or "basic",
        "stability": float(db_card.stability or 0.0),
        "difficulty": float(db_card.difficulty or 0.0),
        "state": db_card.state or 0,
        "step": db_card.step or 0,
        "reps": db_card.reps or 0,
        "last_review": (
            db_card.last_review.isoformat() if db_card.last_review else None
        ),
        "next_review": (
            db_card.next_review.isoformat() if db_card.next_review else None
        ),
        "due_order": db_card.due_order or 0,
        "suspended": bool(db_card.suspended or False),
    }


# ============================================================================
# Core Operations
# ============================================================================

def review_card(
    db: Session,
    card_id: int,
    rating: int,
    user_id: str = "default",
) -> Dict[str, Any]:
    """
    复习一张卡片并更新 FSRS 调度参数.

    Args:
        db: SQLAlchemy database session
        card_id: ID of the card to review
        rating: FSRS rating (1=Again, 2=Hard, 3=Good, 4=Easy)
        user_id: Identifier for the user

    Returns:
        Updated card dictionary with new stability/difficulty/next_review

    Raises:
        ValueError: If card doesn't exist or rating is invalid
        RuntimeError: If FSRS scheduling fails
    """
    try:
        _validate_rating(rating)
        card = db.get(Card, card_id)
        if card is None:
            raise ValueError(f"Card {card_id} does not exist")

        prev_state = card.state
        prev_stability = card.stability
        prev_difficulty = card.difficulty

        # Call the underlying FSRS engine
        _review_card_raw(db, card_id, rating, user_id)

        # Refresh and return
        db.refresh(card)
        result = _card_to_dict(card)
        logger.info(f"Reviewed card {card_id} with rating={rating}, new_stability={result['stability']}")
        return result

    except Exception as e:
        logger.error(f"Review failed for card {card_id}: {e}")
        raise


def get_due_cards(
    db: Session,
    user_id: str,
    *,
    project_id: Optional[int] = None,
    limit: int = 100,
) -> List[Dict[str, Any]]:
    """
    获取到期需要复习的卡片列表 (按 next_review 升序).

    Args:
        db: Database session
        user_id: User identifier
        project_id: Optional project filter
        limit: Maximum number of cards to return

    Returns:
        List of card dictionaries sorted by next_review earliest first
    """
    now = datetime.utcnow()
    cards = _get_due_cards_raw(
        db, user_id=user_id, project_id=project_id, now=now, limit=limit
    )
    return [_card_to_dict(c) for c in cards]


def get_review_stats(
    db: Session,
    user_id: str,
    *,
    project_id: Optional[int] = None,
) -> Dict[str, Any]:
    """
    获取复习统计信息.

    Returns:
        {due_count: int, total_cards: int, new_cards: int, learning_cards: int, review_cards: int}
    """
    stats = _get_review_stats_raw(db, user_id=user_id, project_id=project_id)
    return {
        "due_count": stats.get("due_count", 0),
        "total_cards": stats.get("total_cards", 0),
        "new_cards": stats.get("new_cards", 0),
        "learning_cards": stats.get("learning_cards", 0),
        review_cards": stats.get("review_cards", 0),
    }


def generate_cards_from_node(
    db: Session,
    node_id: int,
    user_id: str,
    content: str,
    count: int = 5,
) -> List[Dict[str, Any]]:
    """
    AI 从知识点内容提炼复习卡片.

    Args:
        db: Database session
        node_id: Knowledge node ID
        user_id: User identifier
        content: Node description/content to base questions on
        count: Number of cards to generate (default 5)

    Returns:
        List of generated card dicts (id, front, back)
    """
    node = db.get(KnowledgeNode, node_id)
    if node is None:
        raise ValueError(f"Node {node_id} does not exist")

    # Delegate to underlying service (which uses LLM via chat_json)
    cards = _generate_cards_from_node_raw(
        db, node_id, user_id, content, count=count
    )
    return [_card_to_dict(c) for c in cards]


# ============================================================================
# Batch Operations
# ============================================================================

def generate_all_cards_for_project(
    db: Session,
    project_id: int,
    user_id: str,
    *,
    count: int = 5,
) -> Dict[str, Any]:
    """
    为项目中所有知识点批量生成复习卡片.

    Args:
        db: Database session
        project_id: Target project
        user_id: User generating cards
        count: Cards per node

    Returns:
        Summary of generation results
    """
    from learning_ext.db.models import KnowledgeNode

    nodes = db.exec(
        select(KnowledgeNode).where(KnowledgeNode.project_id == project_id)
    ).all()

    generated: List[Dict[str, Any]] = []
    skipped = 0
    failed = []

    for node in nodes:
        content = node.description or ""
        if not content.strip():
            skipped += 1
            continue
        try:
            cards = generate_cards_from_node(
                db, node.id, user_id, content, count=count
            )
            generated.extend(cards)
        except Exception as e:
            failed.append({"node_id": node.id, "error": str(e)})

    return {
        "project_id": project_id,
        "total_nodes": len(nodes),
        "generated": len(generated),
        "skipped": skipped,
        "failed_nodes": failed,
    }


# ============================================================================
# Query Helpers
# ============================================================================

def get_card_history(
    db: Session,
    card_id: int,
    limit: int = 50,
) -> List[Dict[str, Any]]:
    """获取卡片的复习历史."""
    from learning_ext.db.models import ReviewLog

    logs = db.exec(
        select(ReviewLog)
        .where(ReviewLog.card_id == card_id)
        .order_by(ReviewLog.reviewed_at.desc())
        .limit(limit)
    ).all()

    return [
        {
            "id": log.id,
            "rating": log.rating,
            "state": log.state,
            "stability": log.stability,
            "difficulty": log.difficulty,
            "reviewed_at": log.reviewed_at.isoformat(),
        }
        for log in logs
    ]


def get_suspension_status(db: Session, card_id: int) -> bool:
    """检查卡片是否被暂停."""
    card = db.get(Card, card_id)
    return bool(card.suspended if card else False)


def set_suspension(db: Session, card_id: int, suspended: bool) -> Dict[str, Any]:
    """设置卡片暂停状态."""
    card = db.get(Card, card_id)
    if card is None:
        raise ValueError(f"Card {card_id} not found")

    old_suspended = card.suspended
    card.suspended = suspended
    db.commit()
    db.refresh(card)

    return {
        "card_id": card_id,
        "old_status": old_suspended,
        "new_status": suspended,
    }


def reset_card_to_new(db: Session, card_id: int) -> Dict[str, Any]:
    """将卡片重置为新卡 (重学模式)."""
    card = db.get(Card, card_id)
    if card is None:
        raise ValueError(f"Card {card_id} not found")

    old_state = card.state
    card.state = _OUR_NEW  # Reset to "new" state
    card.stability = 0.0
    card.difficulty = 0.0
    card.next_review = datetime.utcnow()
    db.commit()
    db.refresh(card)

    return {
        "card_id": card_id,
        "reset_from_state": old_state,
        "new_state": _OUR_NEW,
    }
