"""Review 业务逻辑服务层。

从 ReviewPage 抽取所有业务方法，适配 Session 参数，返回纯 Python 对象/列表，
不包含 Gradio 组件。
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session
from sqlmodel import select

from learning_ext.db.models import Card, ReviewLog
from learning_ext.fsrs_review import (
    RATING_AGAIN, RATING_EASY, RATING_GOOD, RATING_HARD,
    get_due_cards, get_review_stats, review_card,
)

logger = logging.getLogger(__name__)


def get_review_stats(db: Session, user_id: str = "default", project_id: Optional[int] = None) -> dict:
    """获取复习统计（调用 fsrs_review.service）。

    Args:
        db: DB session
        user_id: 用户 ID
        project_id: 项目 ID（None 表示所有项目）

    Returns:
        {due_count, total_cards, new_cards, learning_cards, review_cards}
    """
    return get_review_stats(db, user_id=user_id, project_id=project_id)


def load_review_cards(db: Session, user_id: str, project_id: Optional[int], limit: int = 50) -> List[dict]:
    """获取待复习卡片列表。

    Args:
        db: DB session
        user_id: 用户 ID
        project_id: 项目 ID（None 表示所有项目）
        limit: 最大返回数量

    Returns:
        卡片列表，每个卡片包含 id, front, back 等字段
    """
    if not project_id and project_id != 0:
        # 没有项目 ID 时，需要加载用户的所有到期卡片
        cards = get_due_cards(db, user_id=user_id, project_id=None, limit=limit)
    else:
        cards = get_due_cards(db, user_id=user_id, project_id=project_id, limit=limit)

    # 转换为简单的字典格式便于 UI 使用
    result = []
    for card in cards:
        result.append({
            "id": card.id,
            "front": card.front,
            "back": card.back,
            "node_code": getattr(card, "node_code", None),
            "card_type": card.card_type,
        })
    return result


def record_card_answer(db: Session, card_id: int, is_correct: bool, user_answer: str, project_id: int) -> dict:
    """记录答题，更新 FSRS 参数。

    Args:
        db: DB session
        card_id: 卡片 ID
        is_correct: 是否答对
        user_answer: 用户答案
        project_id: 项目 ID

    Returns:
        包含更新后卡片信息的字典
    """
    try:
        # 根据评分映射到 FSRS rating
        if is_correct:
            # 简单判断：如果用户回答质量不错算 good，否则 good
            rating = RATING_GOOD
        else:
            rating = RATING_AGAIN

        # 使用 review_card 更新 FSRS 参数
        from fsrs import Rating as FRS_Rating

        # 先获取卡片
        card = db.get(Card, card_id)
        if not card:
            raise ValueError(f"Card {card_id} not found")

        # 调用 review_card 进行 FSRS 调度
        from learning_ext.fsrs_review.service import review_card as fsrs_review_card
        updated_card = fsrs_review_card(db, card_id, int(rating), user_id="default")

        # 记录答题日志（可选）
        log = ReviewLog(
            card_id=updated_card.id,
            user_id="default",
            rating=int(rating),
            state=updated_card.state,
            stability=updated_card.stability,
            difficulty=updated_card.difficulty,
        )
        db.add(log)
        db.commit()

        return {
            "success": True,
            "card_id": card_id,
            "rating": int(rating),
            "stability": updated_card.stability,
            "difficulty": updated_card.difficulty,
            "next_review": updated_card.next_review,
        }
    except Exception as e:
        logger.exception("记录答题失败")
        return {"success": False, "error": str(e)}
