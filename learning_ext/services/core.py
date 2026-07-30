"""learning_ext/services/__init__.py — FastAPI 兼容的业务逻辑层.

此模块包装了原始 learning_ext 中的所有业务函数，提供：
1. Session 依赖注入风格 (db: Session 参数)
2. 返回纯 Python 数据结构 (无 Gradio 组件)
3. 明确的类型提示和错误处理
4. 不依赖任何 Gradio/Kotaemon 框架

架构定位：业务逻辑层 (Business Logic Layer) — 前端可独立于 UI 调用此层。
"""

from __future__ import annotations

import logging
import re
import threading
from datetime import datetime, timezone
from typing import List, Optional, Tuple, Generator, Dict, Any

from sqlalchemy.orm import Session
from sqlmodel import select

# ==================== 模型导入 ====================
from learning_ext.db.models import (
    Card, KnowledgeEdge, KnowledgeNode, LearningProject,
    ReviewLog, Task, NodeNote, NodeResource, DailyReport,
)

# ==================== 原始业务逻辑 (直接导入，不做修改) ====================
from learning_ext.fsrs_review import (
    RATING_AGAIN, RATING_EASY, RATING_GOOD, RATING_HARD,
)
from learning_ext.fsrs_review.service import get_due_cards as _get_due_cards
from learning_ext.fsrs_review.service import get_review_stats as _get_review_stats
from learning_ext.fsrs_review.service import review_card as _review_card_internal
from learning_ext.fsrs_review.service import generate_cards_from_node as _generate_cards_from_node_internal
from learning_ext.path_generator import (
    generate_roadmap as _generate_roadmap,
    audit_and_rewrite_roadmap as _audit_and_rewrite,
    save_roadmap as _save_roadmap,
    load_roadmap as _load_roadmap,
    refine_roadmap as _refine_roadmap,
    export_roadmap_bundle as _export_bundle,
    import_roadmap_bundle as _import_bundle,
    replace_project_roadmap as _replace_roadmap,
)
from learning_ext.progress.study import (
    STATUS_PENDING, STATUS_LEARNING, STATUS_MASTERED,
    STATUS_WEAK, STATUS_SKIPPED, PRACTICE_KEYWORDS,
    get_next_learnable_nodes as _get_next_learnable_nodes,
    get_project_progress as _get_project_progress,
    generate_node_summary_to_db as _generate_node_summary_to_db,
    generate_summaries_background as _generate_summaries_background,
    generate_env_checklist as _generate_env_checklist,
    save_env_tasks as _save_env_tasks,
    is_content_valid as _is_content_valid,
    course_code_sort_key, sort_nodes_by_code,
    add_node as _add_node, set_node_status as _set_node_status,
    regenerate_all_content as _regenerate_all_content,
    get_nodes_without_content as _get_nodes_without_content,
)
from learning_ext.project_ops import delete_project as _delete_project_from_ops
from learning_ext.notes import (
    explain_term, fetch_preview, generate_resources,
    get_note, get_resources, save_note, save_resources_to_db,
)
from learning_ext.llm import chat
from learning_ext.feynman.service import feynman_chat, socrates_chat

logger = logging.getLogger(__name__)


# ============================================================================
# FSRS REVIEW SERVICE — 间隔重复复习
# ============================================================================

def review_card(
    db: Session,
    card_id: int,
    rating: int,
    user_id: str = "default",
) -> Dict[str, Any]:
    """复习一张卡片并更新调度，返回更新后的卡片数据."""
    if rating not in (RATING_AGAIN, RATING_EASY, RATING_GOOD, RATING_HARD):
        raise ValueError(f"评分必须是 1-4，收到 {rating}")

    card = db.get(Card, card_id)
    if not card:
        raise ValueError(f"Card {card_id} 不存在")

    # 调用内部 FSRS 逻辑
    _review_card_internal(db, card_id, rating, user_id)
    db.refresh(card)

    return {
        "id": card.id,
        "node_id": card.node_id,
        "front": card.front,
        "back": card.back,
        "stability": card.stability,
        "difficulty": card.difficulty,
        "next_review": card.next_review.isoformat() if card.next_review else None,
    }


def get_due_cards(
    db: Session,
    user_id: str,
    project_id: Optional[int] = None,
    limit: int = 100,
) -> List[Dict[str, Any]]:
    """获取到期需要复习的卡片列表."""
    now = datetime.utcnow()
    cards = _get_due_cards(db, user_id=user_id, project_id=project_id, now=now, limit=limit)
    return [
        {
            "id": c.id,
            "node_id": c.node_id,
            "front": c.front,
            "back": c.back,
            "stability": c.stability or 0.0,
            "difficulty": c.difficulty or 0.0,
            "next_review": c.next_review.isoformat() if c.next_review else None,
        }
        for c in cards
    ]


def get_review_stats(
    db: Session,
    user_id: str,
    project_id: Optional[int] = None,
) -> Dict[str, Any]:
    """获取复习统计数据."""
    stats = _get_review_stats(db, user_id=user_id, project_id=project_id)
    return {
        "due_count": stats.get("due_count", 0),
        "total_cards": stats.get("total_cards", 0),
        "new_cards": stats.get("new_cards", 0),
    }


def generate_cards_from_node(
    db: Session,
    node_id: int,
    user_id: str,
    content: str,
    count: int = 5,
) -> List[Dict[str, Any]]:
    """AI 从知识点内容提炼复习卡片."""
    node = db.get(KnowledgeNode, node_id)
    if not node:
        raise ValueError(f"Node {node_id} 不存在")

    # 使用学习 ext 的生成逻辑
    cards = _generate_cards_from_node_internal(
        db, node_id, user_id, content, count=count
    )
    return [
        {"id": c.id, "front": c.front, "back": c.back}
        for c in cards
    ]


# ============================================================================
# ROADMAP SERVICE — 学习路线规划
# ============================================================================

def generate_roadmap(
    topic: str,
    background: str,
    goal: str,
    weekly_hours: float,
) -> Dict[str, Any]:
    """生成学习路线 (不持久化)."""
    roadmap = _generate_roadmap(topic, background, goal, weekly_hours)
    audited = _audit_and_rewrite(roadmap, topic, background, goal, weekly_hours)
    if "_audit" in audited:
        audited.pop("_audit")
    return audited


def save_project_with_roadmap(
    db: Session,
    user_id: str,
    topic: str,
    background: str = "",
    goal: str = "",
    weekly_hours: float = 10.0,
    roadmap: Optional[Dict[str, Any]] = None,
    title: Optional[str] = None,
) -> Dict[str, Any]:
    """保存路线为项目，返回项目数据."""
    project = _save_roadmap(
        db, user_id=user_id, topic=topic, background=background,
        goal=goal, weekly_hours=weekly_hours, roadmap=roadmap, title=title
    )
    return {
        "id": project.id,
        "title": project.title,
        "topic": project.topic,
        "status": project.status,
        "created_at": project.created_at.isoformat() if project.created_at else None,
    }


def load_project_roadmap(db: Session, project_id: int) -> Dict[str, Any]:
    """加载项目的路线图."""
    roadmap = _load_roadmap(db, project_id)
    return roadmap


def refine_roadmap_insight(current_roadmap: dict, instruction: str) -> dict:
    """按用户意见调整已有路线."""
    refined = _refine_roadmap(current_roadmap, instruction)
    return refined


# ============================================================================
# WORKBENCH SERVICE — 工作台业务逻辑
# ============================================================================

def load_workbench_state(
    db: Session,
    project_id: int,
    user_id: str = "default",
    node_id: Optional[int] = None,
) -> Dict[str, Any]:
    """加载工作台状态 (用于 Next.js Workbench 页面)."""
    project = db.get(LearningProject, project_id)
    if not project or project.user_id != user_id:
        raise ValueError("项目不存在或无权限")

    nodes = db.exec(
        select(KnowledgeNode).where(KnowledgeNode.project_id == project_id)
    ).all()
    sorted_nodes = sort_nodes_by_code(list(nodes))

    # 构建课程选择下拉选项
    choices: List[Tuple[str, str]] = []
    stage_names = {"base": "基础阶段", "strengthen": "强化阶段", "sprint": "冲刺阶段"}

    for stage_key in ["base", "strengthen", "sprint"]:
        stage_nodes = [n for n in sorted_nodes if n.stage == stage_key]
        if stage_nodes:
            choices.append((f"─── {stage_names[stage_key]} ──", "__stage__"))
            for n in stage_nodes:
                status_icon = {
                    STATUS_MASTERED: "✅", STATUS_LEARNING: "📖",
                    STATUS_PENDING: "🔒", "weak": "⚠️", STATUS_SKIPPED: "⏭"
                }.get(n.status, "🔓")
                label = f"  {status_icon} [{n.code}] {n.title}"
                choices.append((label, str(n.id)))

    # 获取可学节点
    learnable = _get_next_learnable_nodes(db, project_id, limit=10)
    learnable_ids = {n.id for n in learnable}

    # 项目进度
    prog = _get_project_progress(db, project_id)

    # 今日任务文本
    today_tasks = _build_today_tasks_text(db, project_id, nodes, len(learnable))

    result = {
        "project": {"id": project.id, "title": project.title, "topic": project.topic},
        "courses": {
            "all_nodes": [
                {"id": n.id, "code": n.code, "title": n.title, "status": n.status}
                for n in sorted_nodes
            ],
            "dropdown_choices": choices,
            "learnable": list(learnable_ids),
        },
        "progress": {
            "bar": f"{'█' * prog['pct']}{'░' * (100 - prog['pct'])}",
            "text": f"{prog['done']}/{prog['total']} ({prog['pct']}%)",
        },
        "today_tasks": today_tasks,
    }

    if node_id:
        node = next((n for n in sorted_nodes if n.id == node_id), None)
        if node:
            result["current"] = {
                "id": node.id, "code": node.code, "title": node.title,
                "description": node.description or ""
            }

    return result


def _build_today_tasks_text(db: Session, project_id: int, nodes: List, learnable_count: int) -> str:
    """构建今日建议任务文本."""
    lines = ["### 🎯 今日学习目标", ""]
    mastered = sum(1 for n in nodes if n.status == STATUS_MASTERED)
    total = len(nodes)
    if total > 0:
        pct = round(mastered / total * 100)
        lines.append(f"**完成度**: {mastered}/{total} ({pct}%)")
        lines.append("")

    tasks = []
    pending = sum(1 for n in nodes if n.status == STATUS_PENDING)
    if pending > 0:
        tasks.append(f"📖 新知识点待学 ({pending} 节)")

    due_cards = get_due_cards(db, user_id="default", project_id=project_id)
    if due_cards:
        tasks.append(f"🔄 复习卡片 ({len(due_cards)} 张到期)")

    if tasks:
        lines.append("**建议任务：**")
        for t in tasks:
            lines.append(f"- {t}")
    else:
        lines.append("*今天没有待办任务！去「学习路线」生成一条新路线吧。*")

    lines.append("")
    lines.append("> 💡 每日建议：每天学 1-2 节 + 复习到期卡片，循序渐进效果最佳。")

    return "\n".join(lines)


def set_node_status(
    db: Session,
    node_id: int,
    status: str,
    user_id: str = "default",
) -> Dict[str, Any]:
    """更新知识点状态."""
    valid = {STATUS_PENDING, STATUS_LEARNING, STATUS_MASTERED, STATUS_WEAK, STATUS_SKIPPED}
    if status not in valid:
        raise ValueError(f"无效状态，允许值: {valid}")

    node = db.get(KnowledgeNode, node_id)
    if not node:
        raise ValueError(f"节点 {node_id} 不存在")

    project = db.get(LearningProject, node.project_id)
    if not project or project.user_id != user_id:
        raise ValueError("无权限操作此节点")

    old_status = node.status
    node.status = status
    db.commit()
    db.refresh(node)

    # 如果标记为 mastered，异步准备后续内容
    if status == STATUS_MASTERED and project:
        topic = project.topic
        pending_nodes = _get_nodes_without_content(db, node.project_id, limit=3)
        if pending_nodes:
            node_ids = [n.id for n in pending_nodes]
            _generate_summaries_background(
                db, node.project_id, topic, node_ids, force=False
            )

    return {
        "success": True,
        "node_id": node.id,
        "old_status": old_status,
        "new_status": status,
    }


def add_course_node(
    db: Session,
    project_id: int,
    title: str,
    description: str = "",
    stage: str = "base",
    difficulty: int = 3,
    hours: float = 2.0,
) -> Dict[str, Any]:
    """添加一个自定义课程节点."""
    if not title.strip():
        raise ValueError("课程标题不能为空")

    project = db.get(LearningProject, project_id)
    if not project:
        raise ValueError("项目不存在")

    node = _add_node(
        db, project_id, title.strip(), description=description,
        stage=stage, difficulty=difficulty, est_hours=hours
    )
    return {
        "success": True,
        "node": {"id": node.id, "code": node.code, "title": node.title}
    }


def generate_node_content(
    db: Session,
    node_id: int,
    user_id: str = "default",
    force: bool = False,
) -> Dict[str, Any]:
    """为节点生成教学内容 (AI 撰写)."""
    node = db.get(KnowledgeNode, node_id)
    if not node:
        raise ValueError(f"节点 {node_id} 不存在")

    project = db.get(LearningProject, node.project_id)
    topic = project.topic if project else ""

    ok = _generate_node_summary_to_db(node_id, topic, force=force)
    return {"success": True, "generated": ok, "node_id": node_id}


# ============================================================================
# MEMORY SERVICE — 记忆相关 (stub)
# ============================================================================

def search_memories(db: Session, user_id: str, query: str, limit: int = 3) -> List[dict]:
    """搜索学习记忆 (stub)."""
    # TODO: 实现基于 embedding 的记忆检索
    return []


# ============================================================================
# CHAT SERVICE — 聊天流式接口 (stub for SSE)
# ============================================================================

def chat_stream(
    db: Session,
    node_id: int,
    query: str,
    user_id: str = "default",
) -> Generator[Dict[str, Any], None, None]:
    """流式聊天响应生成器."""
    try:
        from learning_ext.llm.client import get_llm_client
        client = get_llm_client()

        system_prompt = f"You are a helpful learning assistant discussing Node #{node_id}"

        # 使用 async 调用，用 asyncio.run 同步包装
        import asyncio

        async def _get_response():
            chunks = []
            async for chunk in client.chat_stream(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query},
                ],
                stream=True,
            ):
                chunks.append(chunk)
            return chunks

        chunks = asyncio.run(_get_response())
        for chunk in chunks:
            yield {"chunk": chunk}

        yield {"complete": True}
    except Exception as e:
        yield {"error": str(e)}


# ============================================================================
# DASHBOARD SERVICE — 看板统计
# ============================================================================

def get_dashboard_metrics(db: Session, user_id: str = "default") -> Dict[str, Any]:
    """获取看板统计指标."""
    try:
        proj_count = db.exec(select(LearningProject).where(LearningProject.user_id == user_id)).count()
        node_count = db.exec(select(KnowledgeNode)).count()
        now = datetime.utcnow()
        due_count = len(_get_due_cards(db, user_id=user_id, now=now))

        recent = db.exec(
            select(LearningProject).where(LearningProject.user_id == user_id)
            .order_by(LearningProject.id.desc()).limit(5)
        ).all()

        return {
            "total_projects": proj_count,
            "total_nodes": node_count,
            "due_cards_today": due_count,
            "recent_projects": [
                {"id": p.id, "title": p.title[:30]} for p in recent
            ],
        }
    except Exception as e:
        logger.exception(f"获取看板数据失败: {e}")
        raise
