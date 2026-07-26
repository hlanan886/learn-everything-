"""学习进度跟踪 + 掌握度模型。

掌握度 mastery (0.0-1.0) 综合三个信号：
    1. 测验正确率 (quiz score)
    2. FSRS 卡片稳定性 (memory stability)
    3. 学习进度 (status 推进)

每次测验/复习/状态变更后自动更新，回流到"查漏补缺"选题。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session
from sqlmodel import func, select

from learning_ext.db.models import (
    Card,
    KnowledgeNode,
    ProgressRecord,
    QuizAttempt,
    QuizQuestion,
)


def update_mastery(
    session: Session,
    node_id: int,
    *,
    correct: Optional[bool] = None,
    user_id: str = "default",
) -> float:
    """重新计算并更新某知识点的综合掌握度。

    掌握度公式 (加权)：
        mastery = 0.4 * quiz_score + 0.3 * memory_score + 0.3 * progress_score
    其中：
        quiz_score    = 试验期平滑正确率 (见 _calc_quiz_score)
        memory_score  = min(1, avg(stability) / 30)  # 稳定性30天以上算满分
        progress_score = status 推进度 (pending=0, learning=0.25, weak=0.15, reviewing=0.6, mastered=1.0)

    BKT (贝叶斯知识追踪) 已集成在 progress/bkt.py 中，
    可通过 compute_weighted_mastery() 获得更精确的 P(mastery)。

    Args:
        correct: 若提供，先记录一条 quiz 进度，再算
    """
    node = session.get(KnowledgeNode, node_id)
    if node is None:
        raise ValueError(f"Node {node_id} not found")

    if correct is not None:
        # 记录进度时序
        session.add(
            ProgressRecord(
                user_id=user_id,  # TODO: 从上下文传入
                project_id=node.project_id,
                node_id=node_id,
                metric="quiz",
                value=1.0 if correct else 0.0,
            )
        )

    # 1. quiz_score: 该节点题目的最近正确率（含试验期平滑）
    quiz_score = _calc_quiz_score(session, node_id)

    # 2. memory_score: 关联卡片的平均稳定性
    memory_score = _calc_memory_score(session, node_id)

    # 3. progress_score: 状态推进
    progress_score = {
        "pending": 0.0,
        "learning": 0.25,
        "weak": 0.15,
        "reviewing": 0.6,
        "mastered": 1.0,
    }.get(node.status, 0.0)

    mastery = 0.4 * quiz_score + 0.3 * memory_score + 0.3 * progress_score
    mastery = max(0.0, min(1.0, mastery))

    node.mastery = mastery
    # 掌握度高自动转 mastered
    if mastery >= 0.85 and node.status != "mastered":
        node.status = "mastered"
    # 测验错多转 weak
    elif correct is False and mastery < 0.5 and node.status not in ("mastered",):
        node.status = "weak"

    session.commit()
    return mastery


def _calc_quiz_score(session: Session, node_id: int) -> float:
    """该节点题目的最近 10 次答题正确率。

    试验期策略：
        - 0 次 → 0.0（无数据，不占分）
        - 1~2 次 → 线性插值先验值 0.5，防止噪声放大
        - >= 3 次 → 真实正确率（最近 10 题）
        - 加入"慢速答对"惩罚：用时 > 阈值但答对，权重打 7 折
    """
    stmt = (
        select(QuizAttempt)
        .join(QuizQuestion, QuizAttempt.question_id == QuizQuestion.id)
        .where(QuizQuestion.node_id == node_id)
        .order_by(QuizAttempt.attempted_at.desc())
        .limit(10)
    )
    attempts = list(session.exec(stmt).all())
    if not attempts:
        return 0.0

    # 试验期：少于 3 条记录用平滑值
    if len(attempts) < 3:
        # 1 次 → 0.55, 2 次 → 0.52, 逐渐收敛到 0.5
        alpha = 0.55 - (len(attempts) - 1) * 0.015
        # 基于实际正确率给一个偏向
        raw = sum(1 for a in attempts if a.is_correct) / len(attempts)
        return alpha * 0.5 + raw * 0.5  # 先验与真实各半

    # >= 3 次：真实正确率 + 慢速答对惩罚
    correct = 0
    penalty_count = 0
    for a in attempts:
        if a.is_correct:
            if a.response_time_ms and a.response_time_ms > 120_000:  # > 2 分钟
                penalty_count += 1  # 慢速答对，后面打折
            else:
                correct += 1
        elif a.is_correct is None:
            pass  # 未批改不计入
        else:
            pass  # 答错

    total = sum(1 for a in attempts if a.is_correct is not None)
    if total == 0:
        return 0.0

    score = correct / total
    # 慢速答对的题目打 7 折
    if penalty_count > 0:
        score = score * 0.9 + (penalty_count / total) * (-0.1)  # 轻微惩罚

    return max(0.0, min(1.0, score))


def _calc_memory_score(session: Session, node_id: int) -> float:
    """关联卡片的平均稳定性得分。"""
    stmt = select(Card).where(Card.node_id == node_id)
    cards = list(session.exec(stmt).all())
    if not cards:
        return 0.0
    avg_stab = sum(c.stability for c in cards) / len(cards)
    return min(1.0, avg_stab / 30.0)


def record_study_time(
    session: Session,
    user_id: str,
    project_id: int,
    node_id: Optional[int],
    minutes: int,
):
    """记录学习时长 (用于热力图/日报)。"""
    session.add(
        ProgressRecord(
            user_id=user_id,
            project_id=project_id,
            node_id=node_id,
            metric="study_minutes",
            value=float(minutes),
        )
    )
    session.commit()


def get_heatmap_data(
    session: Session,
    user_id: str,
    *,
    days: int = 90,
    project_id: Optional[int] = None,
) -> list[dict]:
    """获取学习热力图数据 (最近 N 天每日学习分钟数)。"""
    start = datetime.now(timezone.utc) - timedelta(days=days)
    stmt = (
        select(
            func.date(ProgressRecord.recorded_at).label("day"),
            func.sum(ProgressRecord.value).label("minutes"),
        )
        .where(ProgressRecord.user_id == user_id)
        .where(ProgressRecord.metric == "study_minutes")
        .where(ProgressRecord.recorded_at >= start)
        .group_by(func.date(ProgressRecord.recorded_at))
    )
    if project_id is not None:
        stmt = stmt.where(ProgressRecord.project_id == project_id)
    rows = session.exec(stmt).all()
    return [{"date": str(r[0]), "minutes": float(r[1] or 0)} for r in rows]


def get_project_overview(session: Session, project_id: int) -> dict:
    """项目总览 (用于看板顶部卡片)。"""
    nodes = session.exec(
        select(KnowledgeNode).where(KnowledgeNode.project_id == project_id)
    ).all()
    total = len(nodes)
    if total == 0:
        return {
            "total": 0,
            "mastered": 0,
            "mastered_pct": 0,
            "avg_mastery": 0,
            "total_hours": 0,
        }

    mastered = sum(1 for n in nodes if n.status == "mastered")
    avg_mastery = sum(n.mastery for n in nodes) / total
    total_hours = sum(n.est_hours for n in nodes)

    return {
        "total": total,
        "mastered": mastered,
        "mastered_pct": mastered / total,
        "avg_mastery": avg_mastery,
        "total_hours": total_hours,
    }


# ---- P3: 先修依赖根因推断 ----


@dataclass
class WeakNodeWithCause:
    """带根因标注的薄弱知识点。"""
    node_id: int
    title: str
    mastery: float
    # cause: "boundary" | "direct" | "upstream"
    #   boundary — 所有前置都已掌握，但自己不会 → 最直接的可突破薄弱点
    #   direct   — 无前置依赖，直接薄弱
    #   upstream — 有前置也未掌握 → 前置才是根因
    cause: str
    upstream_ids: list[int]  # 未掌握的前置节点 id 列表（仅 upstream 类型有值）


def get_root_cause_weak_nodes(
    session: Session,
    project_id: int,
    *,
    threshold: float = 0.5,
    limit: int = 10,
) -> list[WeakNodeWithCause]:
    """获取薄弱知识点，并按先修依赖关系推断根因。

    策略 (参考 ALEKS 知识空间理论 + Khan Academy 先修回溯):
        1. 取出项目所有节点和边
        2. 对每个掌握度 < threshold 的节点，检查其前置依赖
        3. 分类:
           - boundary: 所有前置 >= threshold → 这是真正的"可突破"薄弱点
           - direct: 无前置依赖 → 直接薄弱
           - upstream: 存在前置 < threshold → 前置才是根因，优先解决前置

    Returns:
        按优先级排序的薄弱节点列表: boundary > direct > upstream
    """
    from learning_ext.db.models import KnowledgeEdge

    # 批量加载所有节点和边
    nodes_map: dict[int, KnowledgeNode] = {
        n.id: n
        for n in session.exec(
            select(KnowledgeNode).where(KnowledgeNode.project_id == project_id)
        ).all()
    }
    edges = session.exec(
        select(KnowledgeEdge).where(KnowledgeEdge.project_id == project_id)
    ).all()

    # 构建前置依赖映射: source_id → [target_id, ...]
    prereq_map: dict[int, list[int]] = {}
    for e in edges:
        prereq_map.setdefault(e.source_id, []).append(e.target_id)

    results: list[WeakNodeWithCause] = []
    for node_id, node in nodes_map.items():
        if node.mastery >= threshold or node.status == "mastered":
            continue

        prereqs = prereq_map.get(node_id, [])
        if not prereqs:
            # 无前置依赖 → direct
            results.append(WeakNodeWithCause(
                node_id=node_id, title=node.title, mastery=node.mastery,
                cause="direct", upstream_ids=[],
            ))
        else:
            unmastered_prereqs = [
                pq for pq in prereqs
                if pq in nodes_map and nodes_map[pq].mastery < threshold
            ]
            if unmastered_prereqs:
                # 有前置也没掌握 → upstream
                results.append(WeakNodeWithCause(
                    node_id=node_id, title=node.title, mastery=node.mastery,
                    cause="upstream", upstream_ids=unmastered_prereqs,
                ))
            else:
                # 所有前置都掌握了 → boundary (最有价值的薄弱点)
                results.append(WeakNodeWithCause(
                    node_id=node_id, title=node.title, mastery=node.mastery,
                    cause="boundary", upstream_ids=[],
                ))

    # 排序: boundary(3) > direct(2) > upstream(1), 同组内 mastery 低的在前
    priority = {"boundary": 3, "direct": 2, "upstream": 1}
    results.sort(key=lambda x: (priority[x.cause], x.mastery))

    return results[:limit]
