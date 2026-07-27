"""学习路径规划服务 — FastAPI 适配层。

包装 path_generator 中的所有业务函数，提供 FastAPI 兼容的接口。
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

from sqlalchemy.orm import Session
from sqlmodel import select

from learning_ext.db.models import KnowledgeEdge, KnowledgeNode, LearningProject
from learning_ext.path_generator import (
    generate_roadmap as _generate_roadmap,
    audit_and_rewrite_roadmap as _audit_and_rewrite,
    audit_existing_roadmap as _audit_existing,
    refine_roadmap as _refine_roadmap,
    save_roadmap as _save_roadmap,
    load_roadmap as _load_roadmap,
    export_roadmap_bundle as _export_bundle,
    import_roadmap_bundle as _import_bundle,
    replace_project_roadmap as _replace_roadmap,
)
from learning_ext.progress.study import course_code_sort_key, sort_nodes_by_logger = logging.getLogger(__name__)


def generate_roadmap(
    topic: str,
    background: str,
    goal: str,
    weekly_hours: float,
    *,
    model_name: Optional[str] = None,
) -> Dict[str, Any]:
    """调用 LLM 生成学习路线 (纯函数，不落库)。"""
    prompt = f"""\[TODO: 实际应调用 build_user_prompt 逻辑\]"""
    # 这里简化实现，实际应复用原始 prompt 构建逻辑
    roadmap = _generate_roadmap(topic, background, goal, weekly_hours, model_name=model_name)
    return roadmap


def audit_and_rewrite_roadmap(
    roadmap: Dict[str, Any],
    topic: str,
    background: str,
    goal: str,
    weekly_hours: float,
    *,
    model_name: Optional[str] = None,
) -> Dict[str, Any]:
    """审计并修订路线."""
    result = _audit_and_rewrite(roadmap, topic, background, goal, weekly_hours, model_name=model_name)
    # 剥离内部审计信息
    if "_audit" in result:
        result.pop("_audit")
    return result


def audit_existing_roadmap(
    roadmap: Dict[str, Any],
    topic: str,
    background: str,
    goal: str,
    weekly_hours: float,
    *,
    model_name: Optional[str] = None,
) -> tuple[Dict[str, Any], Dict[str, Any]]:
    """返回 (audit, improved_roadmap)."""
    improved = _audit_and_rewrite(roadmap, topic, background, goal, weekly_hours, model_name=model_name)
    audit = improved.pop("_audit", {})
    return audit, improved


def refine_roadmap(
    current_roadmap: Dict[str, Any],
    instruction: str,
    *,
    model_name: Optional[str] = None,
) -> Dict[str, Any]:
    """根据用户意见调整已有路线."""
    return _refine_roadmap(current_roadmap, instruction.strip(), model_name=model_name)


def save_roadmap(
    db: Session,
    user_id: str,
    topic: str,
    background: str,
    goal: str,
    weekly_hours: float,
    roadmap: Dict[str, Any],
    title: Optional[str] = None,
) -> Dict[str, Any]:
    """把路线 JSON 持久化为 LearningProject + KnowledgeNode + KnowledgeEdge."""
    project = _save_roadmap(
        db, user_id=user_id, topic=topic, background=background, goal=goal,
        weekly_hours=weekly_hours, roadmap=roadmap, title=title
    )
    roadmap_json = json.loads(project.roadmap_json) if project.roadmap_json else {}
    return {
        "id": project.id,
        "user_id": project.user_id,
        "title": project.title,
        "topic": project.topic,
        "background": project.background,
        "goal": project.goal,
        "weekly_hours": project.weekly_hours,
        "status": project.status,
        "roadmap": roadmap_json,
        "created_at": project.created_at.isoformat() if project.created_at else None,
    }


def load_roadmap(
    db: Session,
    project_id: int,
) -> Dict[str, Any]:
    """从库重建路线 JSON (含节点最新状态)."""
    project = db.get(LearningProject, project_id)
    if project is None:
        raise ValueError(f"Project {project_id} not found")

    nodes = db.exec(select(KnowledgeNode).where(KnowledgeNode.project_id == project_id)).all()
    edges = db.exec(select(KnowledgeEdge).where(KnowledgeEdge.project_id == project_id)).all()

    prereq_map: Dict[str, List[str]] = {}
    code_by_id = {n.id: n.code for n in nodes}
    for e in edges:
        src_code = code_by_id.get(e.source_id, "")
        tgt_code = code_by_id.get(e.target_id, "")
        if src_code and tgt_code:
            prereq_map.setdefault(src_code, []).append(tgt_code)

    sorted_nodes = sort_nodes_by_code(nodes)
    nodes_data = []
    for n in sorted_nodes:
        nodes_data.append({
            "code": n.code,
            "title": n.title,
            "description": n.description or "",
            "stage": n.stage,
            "est_hours": n.est_hours,
            "difficulty": n.difficulty,
            "prerequisites": prereq_map.get(n.code, []),
            "mastery": n.mastery,
            "status": n.status,
        })

    return {
        "summary": project.title,
        "stages": [{"stage": n.stage, "goal": ""} for n in set(n.stage for n in nodes)],
        "nodes": nodes_data,
    }


def export_roadmap_bundle(
    db: Session,
    project_id: int,
) -> str:
    """导出格式化学习路线 JSON bundle."""
    return _export_bundle(db, project_id)


def import_roadmap_bundle(
    db: Session,
    payload: str,
    user_id: str = "default",
) -> Dict[str, Any]:
    """导入路线 JSON，创建新项目."""
    if isinstance(payload, str):
        data = json.loads(payload)
    else:
        data = payload

    kind = data.get("kind")
    if kind == "learn-everything.roadmap":
        project_data = data.get("project", {})
        roadmap = data.get("roadmap", {})
    else:
        project_data = {}
        roadmap = data

    _validate_roadmap_for_exchange(roadmap)
    topic = str(project_data.get("topic") or roadmap.get("summary", "导入的学习路线"))
    project = _import_bundle(db, payload, user_id=user_id)

    return {
        "id": project.id,
        "title": project.title,
        "topic": project.topic,
    }


def replace_project_roadmap(
    db: Session,
    project_id: int,
    roadmap: Dict[str, Any],
) -> Dict[str, Any]:
    """替换项目节点/边，更新路线图."""
    project = _replace_roadmap(db, project_id, roadmap)
    return {
        "id": project.id,
        "title": project.title,
        "updated_at": project.updated_at.isoformat() if project.updated_at else None,
    }


def load_project_info(
    db: Session,
    project_id: int,
) -> Dict[str, Any]:
    """获取项目基本信息."""
    project = db.get(LearningProject, project_id)
    if project is None:
        raise ValueError(f"Project {project_id} not found")
    return {
        "id": project.id,
        "title": project.title,
        "topic": project.topic,
        "background": project.background,
        "goal": project.goal,
        "weekly_hours": project.weekly_hours,
        "status": project.status,
    }


def _validate_roadmap_for_exchange(roadmap: Dict[str, Any]) -> None:
    """验证交换用的路线图结构."""
    if not isinstance(roadmap, dict):
        raise ValueError("学习路线必须是 JSON 对象")
    nodes = roadmap.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        raise ValueError("学习路线缺少 nodes")
    codes = set()
    for idx, node in enumerate(nodes, start=1):
        if not isinstance(node, dict):
            raise ValueError(f"第 {idx} 个节点不是对象")
        for key in ("code", "title"):
            if not str(node.get(key) or "").strip():
                raise ValueError(f"第 {idx} 个节点缺少 {key}")
        code = str(node["code"])
        if code in codes:
            raise ValueError(f"节点编号重复: {code}")
        codes.add(code)
    for node in nodes:
        for prereq in node.get("prerequisites", []) or []:
            if prereq not in codes:
                raise ValueError(f"节点 {node.get('code')} 引用了不存在的前置节点 {prereq}")


def _distinct_stages(nodes: List[Any]) -> List[Dict[str, str]]:
    """提取唯一阶段."""
    seen = []
    for n in nodes:
        stage = n.get("stage", "")
        if not any(s["stage"] == stage for s in seen):
            seen.append({"name": stage, "stage": stage, "goal": ""})
    return seen
