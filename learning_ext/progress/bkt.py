"""贝叶斯知识追踪 (BKT) — Bayesian Knowledge Tracing。

替代简单的线性加权掌握度，用概率模型更精确地估计用户真实掌握程度。

核心思想 (BKT, Corbett & Anderson 1994):
    每个知识点有一个隐藏变量 θ_t ∈ {0, 1}，表示 t 时刻是否掌握。
    观测到的答题结果 x_t ∈ {正确, 错误} 由 θ_t 生成：
        P(x_t=正确 | θ_t=1) = P(不 slip) = 1 - slip
        P(x_t=正确 | θ_t=0) = P(guess) = guess

    每次答题后更新 P(θ_t=1)：
        P(θ_{t+1}=1 | x_t, θ_t=1) = P(learn) * 1 + (1-P(learn)) * 1
        P(θ_{t+1}=1 | x_t, θ_t=0) = P(learn) * 1 + (1-P(learn)) * 0

    简化为标量递推：
        P(mastery_{t+1}) = f(P(mastery_t), x_t, params)

超参数 (可通过 EM 算法从数据学习，这里用经验值):
    - guess: 猜对的概率 → 选择题 0.25, 填空题 0.1
    - slip: 会了但手滑写错 → 0.05
    - learn: 一次答题后从不会到会的概率 → 0.2 (默认)
    - initial: 初始掌握概率 → 0.5
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

from sqlalchemy.orm import Session

from learning_ext.db.models import (
    Card,
    KnowledgeEdge,
    KnowledgeNode,
    QuizAttempt,
    QuizQuestion,
)

logger = logging.getLogger(__name__)


@dataclass
class BKTParams:
    """BKT 超参数。"""
    guess: float = 0.2          # 猜对概率（随题型调整）
    slip: float = 0.05          # 失误概率
    learn: float = 0.25         # 学习概率（答对后掌握的概率提升）
    initial: float = 0.5        # 先验掌握概率


class BayesianKnowledgeTracer:
    """单知识点的 BKT 追踪器。

    维护该知识点的 P(mastery) 及其历史更新轨迹。
    """

    def __init__(self, params: Optional[BKTParams] = None):
        self.params = params or BKTParams()
        self.p_mastery: float = self.params.initial
        self.history: list[dict] = []  # 每次更新的记录

    def update(self, observed_correct: bool, is_learn_opportunity: bool = True) -> float:
        """根据新的观测结果更新 P(mastery)。

        Args:
            observed_correct: 本次答题是否正确
            is_learn_opportunity: 是否为"可学习"的机会（答对才有学习效应，答错只有 slip/guess 效应）

        Returns:
            更新后的 P(mastery)
        """
        p = self.p_mastery
        guess = self.params.guess
        slip = self.params.slip
        learn = self.params.learn if is_learn_opportunity else 0.0

        if observed_correct:
            # P(正确) = P(mastery) * (1-slip) + (1-P(mastery)) * guess
            p_correct = p * (1 - slip) + (1 - p) * guess

            # 后验: P(mastery|正确) = P(正确|mastery)*P(mastery) / P(正确)
            p_posterior = p * (1 - slip) / p_correct if p_correct > 0 else p

            # 学习效应: 答对后有 learn 概率从不会变会
            p_mastery = p_posterior + learn * (1 - p_posterior)
        else:
            # P(错误) = P(mastery) * slip + (1-P(mastery)) * (1-guess)
            p_wrong = p * slip + (1 - p) * (1 - guess)

            # 后验: P(mastery|错误) = P(错误|mastery)*P(mastery) / P(错误)
            p_posterior = p * slip / p_wrong if p_wrong > 0 else p

            # 答错不会触发学习，但会降低掌握概率
            p_mastery = p_posterior

        self.p_mastery = max(0.01, min(0.99, p_mastery))  # 防止极端值
        self.history.append({
            "correct": observed_correct,
            "p_before": p,
            "p_after": self.p_mastery,
        })
        return self.p_mastery

    def predict_correct(self) -> float:
        """预测下一次答对的概率。"""
        return self.p_mastery * (1 - self.params.slip) + (1 - self.p_mastery) * self.params.guess


def compute_bkt_mastery(
    session: Session,
    node_id: int,
    params: Optional[BKTParams] = None,
    limit: int = 20,
) -> float:
    """对某个知识点，基于所有历史答题记录运行 BKT，返回当前 P(mastery)。

    Args:
        session: DB session
        node_id: 知识点 id
        params: BKT 超参数
        limit: 最多取多少次答题记录（从旧到新）
    """
    stmt = (
        select(QuizAttempt)
        .join(QuizQuestion, QuizAttempt.question_id == QuizQuestion.id)
        .where(QuizQuestion.node_id == node_id)
        .where(QuizAttempt.is_correct.isnot(None))
        .order_by(QuizAttempt.attempted_at.asc())  # 从旧到新
        .limit(limit)
    )
    attempts = list(session.exec(stmt).all())
    if not attempts:
        return 0.5  # 无数据时回到先验值

    bkt = BayesianKnowledgeTracer(params)
    for a in attempts:
        bkt.update(observed_correct=bool(a.is_correct))

    return bkt.p_mastery


def get_error_pattern_summary(
    session: Session,
    node_id: int,
    limit: int = 20,
) -> dict:
    """统计某知识点的错题模式。

    Returns:
        {
            "total_attempts": 10,
            "correct": 6,
            "wrong": 4,
            "accuracy": 0.6,
            "error_types": {"concept_gap": 2, "calculation_error": 1, ...},
            "recent_5_accuracy": 0.8,  # 最近5题的正确率（趋势）
        }
    """
    from sqlmodel import desc

    stmt = (
        select(QuizAttempt)
        .join(QuizQuestion, QuizAttempt.question_id == QuizQuestion.id)
        .where(QuizQuestion.node_id == node_id)
        .where(QuizAttempt.is_correct.isnot(None))
        .order_by(desc(QuizAttempt.attempted_at))
        .limit(limit)
    )
    attempts = list(session.exec(stmt).all())
    if not attempts:
        return {"total_attempts": 0}

    correct = sum(1 for a in attempts if a.is_correct)
    error_types: dict[str, int] = {}
    for a in attempts:
        if a.error_type and a.error_type != "none":
            error_types[a.error_type] = error_types.get(a.error_type, 0) + 1

    recent = attempts[:5]
    recent_correct = sum(1 for a in recent if a.is_correct)

    return {
        "total_attempts": len(attempts),
        "correct": correct,
        "wrong": len(attempts) - correct,
        "accuracy": correct / len(attempts),
        "error_types": error_types,
        "recent_5_accuracy": recent_correct / len(recent) if recent else 0,
    }


def compute_weighted_mastery(
    session: Session,
    node_id: int,
    *,
    bkt_weight: float = 0.6,
    quiz_weight: float = 0.15,
    memory_weight: float = 0.15,
) -> tuple[float, dict]:
    """综合多个信号计算最终掌握度（改进版）。

    Args:
        session: DB session
        node_id: 知识点 id
        bkt_weight: BKT 概率权重
        quiz_weight: 简单正确率权重（试验期用）
        memory_weight: 记忆稳定性权重

    Returns:
        (mastery, breakdown) — breakdown 包含各子分数用于调试
    """
    # 1. BKT 概率
    bkt_score = compute_bkt_mastery(session, node_id)

    # 2. 简单正确率（仅用于试验期兜底）
    raw_score = _calc_quiz_score_old(session, node_id)

    # 3. 记忆稳定性
    memory_score = _calc_memory_score(session, node_id)

    # 混合：有足够数据时用 BKT，否则回退到原始正确率
    attempt_count = _count_attempts(session, node_id)
    if attempt_count >= 3:
        final_quiz = bkt_score * bkt_weight + raw_score * quiz_weight
    else:
        final_quiz = raw_score * 0.7 + 0.5 * 0.3  # 试验期偏向先验

    mastery = final_quiz + memory_weight * memory_score
    mastery = max(0.0, min(1.0, mastery))

    return mastery, {
        "bkt": bkt_score,
        "raw_quiz": raw_score,
        "memory": memory_score,
        "attempt_count": attempt_count,
    }


def _calc_quiz_score_old(session: Session, node_id: int) -> float:
    """原始简单正确率（保留作为 BKT 对比基线）。"""
    stmt = (
        select(QuizAttempt)
        .join(QuizQuestion, QuizAttempt.question_id == QuizQuestion.id)
        .where(QuizQuestion.node_id == node_id)
        .where(QuizAttempt.is_correct.isnot(None))
        .order_by(QuizAttempt.attempted_at.desc())
        .limit(10)
    )
    attempts = list(session.exec(stmt).all())
    if not attempts:
        return 0.0
    correct = sum(1 for a in attempts if a.is_correct)
    return correct / len(attempts)


def _count_attempts(session: Session, node_id: int) -> int:
    """统计某知识点的总答题次数。"""
    stmt = (
        select(QuizAttempt)
        .join(QuizQuestion, QuizAttempt.question_id == QuizQuestion.id)
        .where(QuizQuestion.node_id == node_id)
        .where(QuizAttempt.is_correct.isnot(None))
    )
    return len(session.exec(stmt).all())
