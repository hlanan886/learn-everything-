"""学习业务服务适配层 — FastAPI 友好版。

所有函数都接受 SQLAlchemy Session 作为第一个参数，便于在 FastAPI 中通过
依赖注入传递 db 会话。该层不直接依赖 ktem.db.engine.engine，仅导出原始
学习业务函数，实现了业务逻辑与框架的解耦。
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy.orm import Session
from sqlmodel import select

# 导入原始业务逻辑 (不修改原文件，仅适配)
from learning_ext.fsrs_review import (
    RATING_AGAIN,
    RATING_EASY,
    RATING_GOOD,
    RATING_HARD,
    get_due_cards,
    get_review_stats,
    review_card as _review_card,
    generate_cards_from_node as _generate_cards_from_node,
)
from learning_ext.fsrs_review.service import _to_fsrs_card, _apply_fsrs_result
from learning_ext.path_generator import (
    generate_roadmap,
    audit_and_rewrite_roadmap,
    save_roadmap,
    load_roadmap,
    refine_roadmap,
    export_roadmap_bundle,
    import_roadmap_bundle,
    replace_project_roadmap,
)
from learning_ext.progress.study import (
    get_next_learnable_nodes,
    get_project_progress,
    generate_node_summary_to_db,
    generate_summaries_background,
    generate_env_checklist,
    save_env_tasks,
    is_content_valid,
    course_code_sort_key,
    sort_nodes_by_code,
    add_node as _add_node,
    set_node_status as _set_node_status,
    regenerate_all_content as _regenerate_all_content,
    get_nodes_without_content,
)
from learning_ext.project_ops import delete_project as _delete_project

logger = logging.getLogger(__name__)


# ============================================================================
# FSRS 复习服务适配
# ============================================================================

def review_card_fastapi(
    db: Session,
    card_id: int,
    rating: int,
    user_id: str = "default",
) -> dict:
    """复习一张卡片并更新调度 (FastAPI 适配版)。

    Args:
        db: SQLAlchemy 数据库会话
        card_id: 卡片 id
        rating: 1(Again) 2(Hard) 3(Good) 4(Easy)
        user_id: 用户标识

    Returns:
        卡片更新后的数据字典
    """
    # 获取原始 Card 对象
    from learning_ext.db.models import Card

    card = db.get(Card, card_id)
    if card is None:
        raise ValueError(f"Card {card_id} 不存在")

    # 调用原始业务逻辑 (需要先获取 session 对象给内部使用)
    # 注意：review_card 内部也接受 Session，但我们这里用上下文代理
    original_session = db
    # 临时 patch review_card 使用的 session — 实际上 fsds_review.review_card
    # 已经接受 session 参数了，我们直接传入即可
    from learning_ext.fsrs_review.service import review_card as _fsrs_review_card

    _fsrs_review_card(original_session, card_id, rating, user_id)

    # 刷新并返回
    db.refresh(card)
    return {
        "id": card.id,
        "node_id": card.node_id,
        "project_id": card.project_id,
        "front": card.front,
        "back": card.back,
        "stability": card.stability,
        "difficulty": card.difficulty,
        "next_review": card.next_review.isoformat() if card.next_review else None,
    }


def get_due_cards_fastapi(
    db: Session,
    user_id: str = "default",
    *,
    project_id: Optional[int] = None,
    now: Optional[datetime] = None,
    limit: int = 100,
) -> List[dict]:
    """获取到期需要复习的卡片 (FastAPI 适配版)。"""
    cards = get_due_cards(db, user_id=user_id, project_id=project_id, now=now, limit=limit)
    result = []
    for c in cards:
        result.append({
            "id": c.id,
            "node_id": c.node_id,
            "project_id": c.project_id,
            "front": c.front,
            "back": c.back,
            "card_type": c.card_type,
            "stability": c.stability,
            "difficulty": c.difficulty,
            "state": c.state,
            "next_review": c.next_review.isoformat() if c.next_review else None,
        })
    return result


def get_review_stats_fastapi(
    db: Session,
    user_id: str = "default",
    *,
    project_id: Optional[int] = None,
) -> dict:
    """获取复习统计信息 (FastAPI 适配版)."""
    stats = get_review_stats(db, user_id=user_id, project_id=project_id)
    return stats


def generate_cards_from_node_fastapi(
    db: Session,
    node_id: int,
    user_id: str,
    content: str,
    *,
    count: int = 5,
    model_name: Optional[str] = None,
) -> List[dict]:
    """AI 从知识点内容提炼复习卡片 (FastAPI 适配版)."""
    cards = _generate_cards_from_node(db, node_id, user_id, content, count=count, model_name=model_name)
    return [
        {
            "id": c.id,
            "node_id": c.node_id,
            "front": c.front,
            "back": c.back,
            "card_type": c.card_type,
        }
        for c in cards
    ]


# ============================================================================
# 路线规划服务适配
# ============================================================================

def generate_roadmap_fastapi(
    topic: str,
    background: str,
    goal: str,
    weekly_hours: float,
    *,
    model_name: Optional[str] = None,
) -> dict:
    """生成学习路线 (FastAPI 适配版，不持久化)。"""
    roadmap = generate_roadmap(topic, background, goal, weekly_hours, model_name=model_name)
    audited = audit_and_rewrite_roadmap(
        roadmap=roadmap, topic=topic, background=background, goal=goal,
        weekly_hours=weekly_hours, model_name=model_name
    )
    # 去掉内部的 _audit 字段返回给前端
    audited.pop("_audit", None)
    return audited


def save_roadmap_fastapi(
    db: Session,
    user_id: str,
    topic: str,
    background: str,
    goal: str,
    weekly_hours: float,
    roadmap: dict,
    title: Optional[str] = None,
) -> dict:
    """保存学习路线为项目 (FastAPI 适配版)."""
    project = save_roadmap(
        db, user_id=user_id, topic=topic, background=background, goal=goal,
        weekly_hours=weekly_hours, roadmap=roadmap, title=title
    )
    return {
        "id": project.id,
        "user_id": project.user_id,
        "title": project.title,
        "topic": project.topic,
        "background": project.background,
        "goal": project.goal,
        "weekly_hours": project.weekly_hours,
        "status": project.status,
        "created_at": project.created_at.isoformat(),
    }


def load_roadmap_fastapi(
    db: Session,
    project_id: int,
) -> dict:
    """加载项目的学习路线 (FastAPI 适配版)."""
    roadmap = load_roadmap(db, project_id)
    return roadmap


def refine_roadmap_fastapi(
    current_roadmap: dict,
    instruction: str,
    *,
    model_name: Optional[str] = None,
) -> dict:
    """按意见调整已有路线."""
    refined = refine_roadmap(current_roadmap, instruction.strip())
    return refined


def export_roadmap_fastapi(
    db: Session,
    project_id: int,
) -> str:
    """导出学习路线 JSON bundle."""
    return export_roadmap_bundle(db, project_id)


def import_roadmap_fastapi(
    db: Session,
    payload: str,
    user_id: str = "default",
) -> dict:
    """导入学习路线并创建新项目."""
    project = import_roadmap_bundle(db, payload, user_id=user_id)
    return {
        "id": project.id,
        "title": project.title,
        "topic": project.topic,
    }


def replace_project_roadmap_fastapi(
    db: Session,
    project_id: int,
    roadmap: dict,
) -> dict:
    """替换项目路线并批量重生成内容."""
    project = replace_project_roadmap(db, project_id, roadmap)
    return {
        "id": project.id,
        "title": project.title,
        "updated_at": project.updated_at.isoformat() if project.updated_at else None,
    }


# ============================================================================
# 学习推进服务适配
# ============================================================================

def get_next_learnable_nodes_fastapi(
    db: Session,
    project_id: int,
    limit: int = 5,
) -> List[dict]:
    """获取下一个可学的知识点 (FastAPI 适配版)."""
    nodes = get_next_learnable_nodes(db, project_id, limit=limit)
    return [
        {
            "id": n.id,
            "code": n.code,
            "title": n.title,
            "description": n.description or "",
            "stage": n.stage,
            "est_hours": n.est_hours,
            "difficulty": n.difficulty,
            "mastery": n.mastery,
            "status": n.status,
        }
        for n in nodes
    ]


def get_project_progress_fastapi(
    db: Session,
    project_id: int,
) -> dict:
    """项目进度统计 (FastAPI 适配版)."""
    return get_project_progress(db, project_id)


def set_node_status_fastapi(
    db: Session,
    node_id: int,
    status: str,
) -> dict:
    """更新知识点状态."""
    from learning_ext.db.models import KnowledgeNode

    node = _set_node_status(db, node_id, status)
    return {
        "id": node.id,
        "code": node.code,
        "title": node.title,
        "status": node.status,
        "mastery": node.mastery,
    }


def add_node_fastapi(
    db: Session,
    project_id: int,
    title: str,
    description: str = "",
    stage: str = "base",
    code: str = "",
    difficulty: int = 3,
    est_hours: float = 2.0,
) -> dict:
    """向已有项目添加一个自定义知识点."""
    node = _add_node(
        db, project_id, title, description, stage, code, difficulty, est_hours
    )
    return {
        "id": node.id,
        "code": node.code,
        "title": node.title,
        "stage": node.stage,
        "est_hours": node.est_hours,
        "difficulty": node.difficulty,
    }


def generate_node_summary_to_db_fastapi(
    db: Session,
    node_id: int,
    project_topic: str,
    *,
    force: bool = False,
    learning_goal: str = "",
    environment_context: str = "",
) -> bool:
    """为单个节点生成教学内容并落库."""
    # 这个函数依赖于 ktem.db.engine，需要特殊处理
    try:
        from ktem.db.engine import engine as _engine
        from sqlalchemy.orm import sessionmaker

        SessionLocal = sessionmaker(_engine)
        with SessionLocal() as local_db:
            return generate_node_summary_to_db(
                node_id, project_topic, force=force,
                learning_goal=learning_goal,
                environment_context=environment_context
            )
    except Exception as e:
        logger.error(f"生成节点摘要失败: {e}")
        return False


def generate_summaries_background_fastapi(
    db: Session,
    project_id: int,
    project_topic: str,
    node_ids: List[int],
    max_workers: int = 3,
    *,
    force: bool = False,
    learning_goal: str = "",
    environment_context: str = "",
) -> str:
    """启动后台线程池生成教学内容 (返回任务 ID)."""
    import threading
    task_id = f"bg-{int(threading.current_thread().ident) - 0x1000}-{project_id}"
    # 在实际生产中应该把任务存入 Redis/DB 以便追踪
    generate_summaries_background(
        project_id, project_topic, node_ids, max_workers=max_workers,
        force=force, learning_goal=learning_goal,
        environment_context=environment_context
    )
    return task_id


def generate_env_checklist_fastapi(
    project_topic: str,
    background: str = "",
    *,
    model_name: Optional[str] = None,
) -> str:
    """为学习主题生成环境配置清单."""
    return generate_env_checklist(project_topic, background, model_name=model_name)


def save_env_tasks_fastapi(
    db: Session,
    project_id: int,
    env_markdown: str,
) -> dict:
    """把环境配置清单落库为 Task."""
    tasks = save_env_tasks(db, project_id, env_markdown)
    return {
        "project_id": project_id,
        "task_count": len(tasks),
        "tasks": [
            {"id": t.id, "title": t.title, "status": t.status} for t in tasks
        ],
    }


def regenerate_all_content_fastapi(
    db: Session,
    project_id: Optional[int] = None,
    *,
    force: bool = False,
) -> dict:
    """批量重新生成教学内容."""
    result = _regenerate_all_content(project_id=project_id, force=force)
    result["details"] = [d for d in result["details"][:20]]  # 截断长列表
    return result


# ============================================================================
# 项目管理服务适配
# ============================================================================

def delete_project_fastapi(
    db: Session,
    project_id: int,
) -> dict:
    """删除项目及其相关学习数据."""
    result = _delete_project(db, project_id)
    return {
        "deleted": result["deleted"],
        "total": sum(result.values()),
    }


def get_nodes_without_content_fastapi(
    db: Session,
    project_id: int,
    limit: int = 50,
) -> List[dict]:
    """获取还没有教学内容的节点."""
    nodes = get_nodes_without_content(db, project_id, limit=limit)
    return [
        {"id": n.id, "code": n.code, "title": n.title, "description": n.description[:100] or ""}
        for n in nodes
    ]
