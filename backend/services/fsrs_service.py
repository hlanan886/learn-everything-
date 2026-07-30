"""FSRS 复习服务包装层 - 为 FastAPI 路由提供 FSRS 业务逻辑适配。

此模块封装 learning_ext.fsrs_review.service 中的底层 FSRS 算法，
提供高阶业务接口供 API 路由层调用，同时支持异常转换、日志追踪和参数校验。
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from learning_ext.fsrs_review.service import (
    review_card as _review_card,
    get_due_cards as _get_due_cards,
    get_review_stats as _get_review_stats,
    generate_cards_from_node as _generate_cards_from_node,
)

from backend.deps import LocalSession

logger = logging.getLogger(__name__)

# ── 评分常量 ────────────────────────────────────────────────
RATING_AGAIN = 1  # 遗忘 / 完全不记得
RATING_HARD = 2   # 困难 / 部分记得
RATING_GOOD = 3   # 良好 / 完整记得
RATING_EASY = 4   # 简单 / 轻松回忆

VALID_RATINGS = (RATING_AGAIN, RATING_HARD, RATING_GOOD, RATING_EASY)

# ── 评分等级文字映射 ─────────────────────────────────────────
RATING_LABELS = {
    RATING_AGAIN: "Again (遗忘)",
    RATING_HARD: "Hard (困难)",
    RATING_GOOD: "Good (良好)",
    RATING_EASY: "Easy (简单)",
}

# ── 评分→预期下次复习天数（FSRS v6 典型参考值，实际值由算法动态计算）─
RATING_EXPECTED_DAYS = {
    RATING_AGAIN: 0,    # 立即或 <1天
    RATING_HARD: 3,     # 3天
    RATING_GOOD: 7,     # 7天
    RATING_EASY: 30,    # 30天
}


def get_session() -> Session:
    """获取新的数据库会话。"""
    return LocalSession()


def validate_rating(rating: int) -> None:
    """校验评分是否合法。

    Args:
        rating: 评分值 (1-4)

    Raises:
        ValueError: 评分不在合法范围内
    """
    if rating not in VALID_RATINGS:
        raise ValueError(
            f"评分必须为 {VALID_RATINGS} (含义: "
            f"1=遗忘, 2=困难, 3=良好, 4=简单), "
            f"收到 {rating}"
        )


def review_card(
    card_id: int,
    rating: int,
    user_id: str = "default",
) -> Dict[str, Any]:
    """执行一张卡片的复习评分。

    Args:
        card_id: 卡片 ID
        rating: 评分 (1=Again, 2=Hard, 3=Good, 4=Easy)
        user_id: 用户标识

    Returns:
        包含复习结果的字典：
        {
            "success": bool,
            "card_id": int,
            "rating": int,
            "stability": float,
            "difficulty": float,
            "state": int,
            "reps": int,
            "last_review": str (ISO格式) | None,
            "next_review": str (ISO格式) | None,
            "review_interval_days": int
        }

    Raises:
        ValueError: 评分无效或卡片不存在
        RuntimeError: FSRS 调度失败
    """
    # 1. 参数校验
    validate_rating(rating)
    logger.info("复习卡片: card_id=%s, rating=%s(%s)",
                card_id, rating, RATING_LABELS.get(rating, "未知"))

    # 2. 执行 FSRS 算法
    db = get_session()
    try:
        # _review_card 会在内部完成 fsrs 调度、更新卡片、写日志、commit
        updated = _review_card(db, card_id, rating=rating, user_id=user_id)

        # 3. 计算距离下次复习的天数
        from datetime import timezone as dt_timezone
        now = datetime.now(dt_timezone.utc)
        if updated.next_review:
            # 如果 next_review 是 naive datetime，先转 aware
            nxt = updated.next_review
            if hasattr(nxt, "tzinfo") and nxt.tzinfo is None:
                nxt = nxt.replace(tzinfo=dt_timezone.utc)
            interval_days = max(0, (nxt - now).days)
        else:
            interval_days = 0

        result = {
            "success": True,
            "card_id": updated.id,
            "rating": rating,
            "stability": float(updated.stability or 0.0),
            "difficulty": float(updated.difficulty or 0.0),
            "state": int(updated.state or 0),
            "reps": int(updated.reps or 0),
            "last_review": (
                updated.last_review.isoformat()
                if updated.last_review else None
            ),
            "next_review": (
                updated.next_review.isoformat()
                if updated.next_review else None
            ),
            "review_interval_days": interval_days,
        }

        logger.info("复习完成: card_id=%s, interval=%s天, stability=%.2f, difficulty=%.2f",
                    card_id, interval_days, result["stability"], result["difficulty"])
        return result

    except ValueError as e:
        logger.error("复习失败(参数错误): %s", e)
        raise
    except RuntimeError as e:
        logger.error("复习失败(FSRS错误): %s", e)
        raise
    finally:
        db.close()


def get_due_cards(
    project_id: int,
    user_id: str = "default",
    limit: int = 100,
) -> List[Dict[str, Any]]:
    """获取指定项目到期需要复习的卡片。

    Args:
        project_id: 项目 ID
        user_id: 用户标识
        limit: 最大返回卡片数

    Returns:
        到期卡片列表，每项包含：
        {
            "card_id": int,
            "front": str,
            "back": str,
            "card_type": str,
            "stability": float,
            "difficulty": float,
            "state": int,
            "next_review": str (ISO格式),
            "due_order": int
        }
    """
    db = get_session()
    try:
        cards = _get_due_cards(
            db,
            user_id=user_id,
            project_id=project_id,
            limit=limit,
        )
        result = []
        for c in cards:
            result.append({
                "card_id": c.id,
                "node_id": c.node_id,
                "front": c.front or "",
                "back": c.back or "",
                "card_type": c.card_type or "basic",
                "stability": float(c.stability or 0.0),
                "difficulty": float(c.difficulty or 0.0),
                "state": int(c.state or 0),
                "next_review": c.next_review.isoformat() if c.next_review else "",
                "due_order": int(c.due_order or 0),
            })
        logger.info("获取到期卡片: project_id=%s, count=%s", project_id, len(result))
        return result
    finally:
        db.close()


def get_review_stats(
    project_id: int,
    user_id: str = "default",
) -> Dict[str, Any]:
    """获取卡片复习统计信息。

    Args:
        project_id: 项目 ID
        user_id: 用户标识

    Returns:
        统计信息：
        {
            "due_count": int,
            "total_cards": int,
            "new_cards": int,
            "learning_cards": int,
            "review_cards": int,
            "estimated_minutes": int
        }
    """
    db = get_session()
    try:
        stats = _get_review_stats(db, user_id=user_id, project_id=project_id)

        # 估算复习时间：学习卡 15s/张，复习卡 8s/张
        learning_minutes = (stats.get("new_cards", 0) + stats.get("learning_cards", 0)) * 15 / 60
        review_minutes = stats.get("review_cards", 0) * 8 / 60
        estimated_minutes = max(1, int(learning_minutes + review_minutes))

        result = {
            **stats,
            "estimated_minutes": estimated_minutes,
        }
        logger.info("复习统计: project_id=%s, total=%s, due=%s",
                    project_id, result["total_cards"], result["due_count"])
        return result
    finally:
        db.close()


def generate_cards(
    node_id: int,
    content: str,
    user_id: str = "default",
    count: int = 5,
) -> List[Dict[str, Any]]:
    """基于知识点内容，AI 生成复习卡片。

    Args:
        node_id: 知识点节点 ID
        content: 知识点内容文本
        user_id: 用户标识
        count: 生成的卡片数量

    Returns:
        生成的卡片列表，每项包含 card 的基本字段
    """
    db = get_session()
    try:
        cards = _generate_cards_from_node(
            db,
            node_id=node_id,
            user_id=user_id,
            content=content,
            count=count,
        )
        result = [
            {
                "card_id": c.id,
                "node_id": c.node_id,
                "front": c.front,
                "back": c.back,
                "card_type": c.card_type,
                "next_review": c.next_review.isoformat() if c.next_review else "",
            }
            for c in cards
        ]
        logger.info("AI生成卡片: node_id=%s, count=%s", node_id, len(result))
        return result
    finally:
        db.close()


# ── 模块内自测函数 ─────────────────────────────────────────────

def get_expected_interval(rating: int) -> int:
    """获取评分对应的预期复习间隔天数（参考值）。

    Args:
        rating: 评分 (1-4)

    Returns:
        预期天数
    """
    return RATING_EXPECTED_DAYS.get(rating, 7)
