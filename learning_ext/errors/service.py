"""错题本服务：聚合错误答题记录，按知识点分组。

数据源: QuizAttempt (is_correct=False) + QuizQuestion + KnowledgeNode
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlmodel import Session, col, func, select

from learning_ext.db.models import KnowledgeNode, QuizAttempt, QuizQuestion

logger = logging.getLogger(__name__)


def get_error_attempts(
    session: Session,
    user_id: str = "default",
    project_id: Optional[int] = None,
    limit: int = 100,
) -> list[dict]:
    """获取错误答题记录，含题目、用户答案、正确答案、反馈、所属节点。

    Returns:
        [{"attempt_id": ..., "question": ..., "your_answer": ...,
          "correct_answer": ..., "explanation": ..., "feedback": ...,
          "node_title": ..., "node_code": ..., "project_id": ...,
          "attempted_at": ...}, ...]
    """
    stmt = (
        select(QuizAttempt, QuizQuestion, KnowledgeNode)
        .join(QuizQuestion, QuizAttempt.question_id == QuizQuestion.id)
        .outerjoin(KnowledgeNode, QuizQuestion.node_id == KnowledgeNode.id)
        .where(col(QuizAttempt.is_correct) == False)  # noqa: E712
        .where(col(QuizAttempt.user_id) == user_id)
        .order_by(col(QuizAttempt.attempted_at).desc())
        .limit(limit)
    )
    if project_id is not None:
        stmt = stmt.where(col(QuizQuestion.quiz_id).in_(
            select(QuizQuestion.quiz_id).where(
                col(QuizQuestion.node_id).in_(
                    select(KnowledgeNode.id).where(
                        col(KnowledgeNode.project_id) == project_id
                    )
                )
            )
        ))

    rows = session.exec(stmt).all()
    results = []
    for attempt, question, node in rows:
        results.append({
            "attempt_id": attempt.id,
            "question_id": question.id,
            "question": question.stem,
            "qtype": question.qtype,
            "your_answer": attempt.user_answer or "(未作答)",
            "correct_answer": question.answer,
            "explanation": question.explanation or "",
            "feedback": attempt.feedback or "",
            "node_title": node.title if node else "未知节点",
            "node_code": node.code if node else "",
            "node_id": node.id if node else None,
            "project_id": node.project_id if node else None,
            "attempted_at": attempt.attempted_at,
        })
    return results


def group_errors_by_node(
    session: Session,
    user_id: str = "default",
    project_id: Optional[int] = None,
) -> dict[str, list[dict]]:
    """按知识点分组错题。

    Returns:
        {"[1.2] 核心概念": [error_records...], ...}
    """
    errors = get_error_attempts(session, user_id, project_id, limit=500)
    grouped: dict[str, list[dict]] = {}
    for e in errors:
        key = f"[{e['node_code']}] {e['node_title']}" if e["node_code"] else e["node_title"]
        grouped.setdefault(key, []).append(e)
    return grouped


def get_error_stats(
    session: Session,
    user_id: str = "default",
    project_id: Optional[int] = None,
) -> dict:
    """错题统计: 总数 / 近7天 / 各节点分布。"""
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)

    stmt = select(QuizAttempt).where(
        col(QuizAttempt.user_id) == user_id,
        col(QuizAttempt.is_correct) == False,  # noqa: E712
    )
    if project_id is not None:
        stmt = stmt.where(col(QuizAttempt.question_id).in_(
            select(QuizQuestion.id).where(
                col(QuizQuestion.node_id).in_(
                    select(KnowledgeNode.id).where(
                        col(KnowledgeNode.project_id) == project_id
                    )
                )
            )
        ))

    total = len(list(session.exec(stmt).all()))
    week_stmt = stmt.where(col(QuizAttempt.attempted_at) >= week_ago)
    week_count = len(list(session.exec(week_stmt).all()))

    # 按节点分组
    node_stmt = (
        select(KnowledgeNode.title, KnowledgeNode.code,
               func.count(QuizAttempt.id).label("cnt"))
        .join(QuizQuestion, KnowledgeNode.id == QuizQuestion.node_id)
        .join(QuizAttempt, QuizQuestion.id == QuizAttempt.question_id)
        .where(
            col(QuizAttempt.user_id) == user_id,
            col(QuizAttempt.is_correct) == False,  # noqa: E712
        )
        .group_by(KnowledgeNode.id)
        .order_by(func.count(QuizAttempt.id).desc())
    )
    if project_id is not None:
        node_stmt = node_stmt.where(col(KnowledgeNode.project_id) == project_id)

    node_rows = session.exec(node_stmt).all()
    node_distribution = [
        {"title": r[0], "code": r[1], "count": r[2]} for r in node_rows
    ]

    return {
        "total": total,
        "week_count": week_count,
        "by_node": node_distribution,
    }
