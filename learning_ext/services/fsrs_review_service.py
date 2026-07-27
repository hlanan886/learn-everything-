"""FSRS 间隔重复复习服务 — FastAPI 适配层。

此模块包装了 learning_ext.fsrs_review.service 中的所有函数，
添加 FastAPI 兼容的错误处理和类型提示。
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy.orm import Session
from sqlmodel import select

from learning_ext.db.models import Card, ReviewLog, KnowledgeEdge, LearningProject
from learning_ext.fsrs_review import (
    RATING_AGAIN,
    RATING_EASY,
    RATING_GOOD,
    RATING_HARD,
    get_due_cards as _get_due_cards,
    get_review_stats as _get_review_stats,
    review_card as _review_card_internal,
    generate_cards_from_node as _generate_cards_from_node_internal,
)
from learning_ext.fsrs_review.service import (
    _to_fsrs_card, _to_naive_utc, _apply_fsrs_result, _get_scheduler,
    _VALID_RATINGS, _STATE_TO_FSRS, _FSRS_TO_STATE, _OUR_NEW,
)

logger = logging.getLogger(__name__)


# ============================================================================
# 核心 FSRS 操作
# ============================================================================

def review_card(
    db: Session,
    card_id: int,
    rating: int,
    user_id: str = "default",
) -> dict:
    """
    复习一张卡片并更新调度。

    Args:
        db: SQLAlchemy 数据库会话
        card_id: 卡片 id
        rating: 1(Again) 2(Hard) 3(Good) 4(Easy)
        user_id: 用户标识

    Returns:
        更新后的卡片数据字典

    Raises:
        ValueError: 卡片不存在或评分无效
        RuntimeError: FSRS 调度失败
    """
    if rating not in _VALID_RATINGS:
        raise ValueError(f"rating 必须为 {_VALID_RATINGS}，收到 {rating}")

    card = db.get(Card, card_id)
    if card is None:
        raise ValueError(f"Card {card_id} 不存在")

    prev_state = card.state
    prev_stability = card.stability
    prev_difficulty = card.difficulty

    fcard = _to_fsrs_card(card)
    scheduler = _get_scheduler()
    from fsrs import Rating as FRSRating

    try:
        rating_enum = FRSRating(rating)
        new_fcard, _log = scheduler.review_card(fcard, rating_enum)
    except Exception as e:
        logger.exception("fsrs 调度失败, card_id=%s rating=%s", card_id, rating)
        raise RuntimeError(f"FSRS 调度失败: {e}") from e

    _apply_fsrs_result(new_fcard, card)
    card.reps = (card.reps or 0) + 1

    # 写复习日志
    db.add(
        ReviewLog(
            card_id=card.id,
            user_id=user_id,
            rating=rating,
            state=prev_state,
            stability=card.stability,
            difficulty=card.difficulty,
        )
    )
    db.commit()
    db.refresh(card)

    return {
        "id": card.id,
        "node_id": card.node_id,
        "project_id": card.project_id,
        "front": card.front,
        "back": card.back,
        "card_type": card.card_type,
        "stability": card.stability,
        "difficulty": card.difficulty,
        "state": card.state,
        "step": card.step,
        "reps": card.reps,
        "last_review": card.last_review.isoformat() if card.last_review else None,
        "next_review": card.next_review.isoformat() if card.next_review else None,
        "suspended": card.suspended,
    }


def get_due_cards(
    db: Session,
    user_id: str = "default",
    *,
    project_id: Optional[int] = None,
    now: Optional[datetime] = None,
    limit: int = 100,
) -> List[dict]:
    """
    获取到期需要复习的卡片。

    Args:
        db: SQLAlchemy 数据库会话
        user_id: 用户标识
        project_id: 项目筛选 (可选)
        now: 当前时间 (默认 UTC now)
        limit: 返回上限

    Returns:
        卡片列表 (按 next_review 升序)
    """
    now = now or datetime.utcnow()
    cards = _get_due_cards(db, user_id=user_id, project_id=project_id, now=now, limit=limit)
    result = []
    for c in cards:
        result.append({
            "id": c.id,
            "node_id": c.node_id,
            "project_id": c.project_id,
            "front": c.front,
            "back": c.back,
            "card_type": c.card_type or "basic",
            "stability": c.stability or 0.0,
            "difficulty": c.difficulty or 0.0,
            "state": c.state or 0,
            "step": c.step or 0,
            "reps": c.reps or 0,
            "last_review": c.last_review.isoformat() if c.last_review else None,
            "next_review": c.next_review.isoformat() if c.next_review else None,
            "due_order": c.due_order or 0,
            "suspended": c.suspended or False,
        })
    return result


def get_review_stats(
    db: Session,
    user_id: str = "default",
    *,
    project_id: Optional[int] = None,
) -> dict:
    """
    获取复习统计信息（用于看板）。

    Returns:
        {due_count: int, total_cards: int, new_cards: int, learning_cards: int, review_cards: int}
    """
    stats = _get_review_stats(db, user_id=user_id, project_id=project_id)
    return stats


# ============================================================================
# 卡片生成
# ============================================================================

def generate_cards_from_node(
    db: Session,
    node_id: int,
    user_id: str,
    content: str,
    *,
    count: int = 5,
    model_name: Optional[str] = None,
) -> List[dict]:
    """
    AI 从知识点内容提炼复习卡片。

    Args:
        db: SQLAlchemy 数据库会话
        node_id: 节点 id
        user_id: 用户标识
        content: 知识点描述内容
        count: 期望生成的卡片数
        model_name: LLM 模型名称 (可选)

    Returns:
        生成的卡片列表
    """
    from learning_ext.llm import chat_json

    node = db.get(KnowledgeNode, node_id)
    if node is None:
        raise ValueError(f"Node {node_id} 不存在")

    prompt = f"""请基于以下知识点内容，提炼 {count} 张用于间隔重复复习的卡片。

【知识点】{node.title}
【说明】{node.description or ""}
【内容】
{content or "(无额外内容, 基于知识点标题和说明出题)"}

返回 JSON：{{"cards":[{{"front":"问题","back":"答案","card_type":"basic|cloze|concept"}}]}}

卡片质量要求：
- front/back 必须具体，不能是空泛问题
- 至少包含 1 道 concept 题和 1 道 cloze 题
只返回 JSON。"""

    result = chat_json(prompt, model_name=model_name)
    if isinstance(result, list):
        items = result
    elif isinstance(result, dict):
        items = result.get("cards") or result.get("items") or []
    else:
        items = []

    cards = []
    for item in items[:count]:
        if not isinstance(item, dict):
            continue
        front = (item.get("front") or "").strip()
        back = (item.get("back") or "").strip()
        if not front or not back:
            continue
        card = Card(
            user_id=user_id,
            node_id=node_id,
            project_id=node.project_id,
            front=front,
            back=back,
            card_type=item.get("card_type") or "basic",
        )
        db.add(card)
        cards.append(card)

    if cards:
        db.commit()

    return [
        {
            "id": c.id,
            "node_id": c.node_id,
            "project_id": c.project_id,
            "front": c.front,
            "back": c.back,
            "card_type": c.card_type,
        }
        for c in cards
    ]
