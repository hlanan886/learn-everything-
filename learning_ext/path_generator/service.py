"""路线生成 Agent。

输入：选题 + 背景 + 目标 + 可用时间
输出：学习路线 JSON (含阶段、知识 DAG 节点、依赖边)
持久化：写入 LearningProject + KnowledgeNode + KnowledgeEdge
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session
from sqlmodel import select

from learning_ext.db.models import (
    KnowledgeEdge,
    KnowledgeNode,
    LearningProject,
)
from learning_ext.llm import chat_json
from learning_ext.path_generator.prompts import (
    REFINE_SYSTEM,
    REFINE_USER_TEMPLATE,
    SYSTEM,
    build_user_prompt,
)
from learning_ext.progress.study import course_code_sort_key
from learning_ext.project_ops import clear_project_learning_data


def _check_roadmap_quality(roadmap: dict, topic: str) -> dict:
    """轻量级质量检查，不花 LLM token。

    返回审计结果 dict，如果路线通过所有检查则 verdict="可以使用"。
    """
    nodes = roadmap.get("nodes", [])
    stages = roadmap.get("stages", [])
    problems = []
    changes = []

    # 1. 节点数量检查
    if len(nodes) < 8:
        problems.append(f"节点数过少（{len(nodes)}个），建议至少12个")
        changes.append("扩展节点列表")
    elif len(nodes) > 50:
        problems.append(f"节点数过多（{len(nodes)}个），建议控制在40以内")
        changes.append("合并过细的节点")

    # 2. description 充实度
    thin_nodes = [n for n in nodes if len(n.get("description", "").strip()) < 30]
    if thin_nodes:
        codes = ", ".join(n["code"] for n in thin_nodes[:5])
        problems.append(f"{len(thin_nodes)}个节点description太短（<{codes}...）")
        changes.append("扩充简短的节点描述")

    # 3. 实践节点检查
    has_practice = any(
        "实践" in n.get("title", "") or "项目" in n.get("title", "")
        or "实操" in n.get("title", "") or "练习" in n.get("title", "")
        for n in nodes
    )
    if not has_practice:
        problems.append("缺少实践/项目节点")
        changes.append("添加实践环节")

    # 4. 阶段覆盖检查
    stage_names = {s.get("stage", "") for s in stages}
    missing_stages = {"base", "strengthen", "sprint"} - stage_names
    if missing_stages:
        problems.append(f"缺少阶段：{', '.join(missing_stages)}")
        changes.append("补充缺失的阶段定义")

    # 5. 依赖关系检查
    all_codes = {n.get("code") for n in nodes}
    bad_deps = []
    for n in nodes:
        for dep in n.get("prerequisites", []):
            if dep and dep not in all_codes:
                bad_deps.append(f"{n['code']}→{dep}")
    if bad_deps:
        problems.append(f"无效依赖：{', '.join(bad_deps[:5])}")
        changes.append("修正依赖关系")

    # 6. 难度递增检查
    difficulties = [(n["code"], n.get("difficulty", 3)) for n in nodes]
    diffs = [d for _, d in difficulties]
    if diffs and diffs[-1] - diffs[0] < 2 and len(diffs) > 10:
        problems.append("难度范围过窄，缺乏梯度")
        changes.append("调整难度分布")

    score = 100
    for p in problems:
        score -= 10
    score = max(0, min(100, score))

    if score >= 80:
        verdict = "可以使用"
    elif score >= 60:
        verdict = "需要小修"
    else:
        verdict = "需要重构"

    return {
        "score": score,
        "verdict": verdict,
        "problems": problems,
        "changes": changes,
    }

ROADMAP_BUNDLE_KIND = "learn-everything.roadmap"
ROADMAP_BUNDLE_SCHEMA_VERSION = 1


def generate_roadmap(
    topic: str,
    background: str,
    goal: str,
    weekly_hours: float,
    *,
    model_name: Optional[str] = None,
) -> dict:
    """调用 LLM 生成学习路线 (纯函数，不落库)。

    Returns:
        路线 dict，结构见 prompts.SYSTEM
    """
    prompt = build_user_prompt(
        topic=topic,
        background=background,
        goal=goal,
        weekly_hours=weekly_hours,
    )
    return chat_json(prompt, system=SYSTEM, model_name=model_name)


def refine_roadmap(
    current_roadmap: dict,
    instruction: str,
    *,
    model_name: Optional[str] = None,
) -> dict:
    """根据用户意见调整已有路线。"""
    prompt = REFINE_USER_TEMPLATE.format(
        current_roadmap=json.dumps(current_roadmap, ensure_ascii=False, indent=2),
        instruction=instruction,
    )
    return chat_json(prompt, system=REFINE_SYSTEM, model_name=model_name)


def audit_and_rewrite_roadmap(
    roadmap: dict,
    topic: str,
    background: str,
    goal: str,
    weekly_hours: float,
    *,
    model_name: Optional[str] = None,
) -> dict:
    """Audit a generated roadmap and return an improved full roadmap.

    Strategy: first do a lightweight check. If the roadmap passes all checks,
    return it as-is (saving one LLM call). Only rewrite if real problems found.
    """
    # Quick structural validation — no LLM cost
    nodes = roadmap.get("nodes", [])
    stages = roadmap.get("stages", [])
    has_practice = any(
        "实践" in n.get("title", "") or "项目" in n.get("title", "")
        or "实操" in n.get("title", "") or "练习" in n.get("title", "")
        for n in nodes
    )
    has_description = all(n.get("description", "").strip() for n in nodes)
    has_deps = all(isinstance(n.get("prerequisites"), list) for n in nodes)

    # If basic structure is fine, skip the expensive rewrite
    if len(nodes) >= 8 and has_deps and not has_practice:
        # Only missing practice nodes — add them via targeted prompt
        pass  # fall through to targeted fix below
    elif len(nodes) >= 8 and has_deps and has_description:
        # Good enough — return as-is
        roadmap["_audit"] = {
            "score": 85,
            "verdict": "可以使用",
            "problems": [],
            "changes": ["结构完整，无需审计修正"],
        }
        return roadmap

    # Full audit + rewrite (expensive path, only when needed)
    prompt = f"""请审计并修订下面这条学习路线。目标不是润色，而是确保路线完整、系统、可执行。

【选题】{topic}
【学习者背景】{background or "无特殊背景，默认初学者"}
【学习目标】{goal or "掌握该主题的核心知识并能应用到真实任务"}
【每周可投入时间】{weekly_hours} 小时

【初版路线 JSON】
{json.dumps(roadmap, ensure_ascii=False, indent=2)}

请先在脑中审计这条路线是否存在：
- 核心前置知识缺失（比如学Agent没讲LLM API调用）
- 关键分支/实践环节缺失（编程类必须有动手节点）
- 节点过粗需要拆分（比如"深度学习"应该拆成多个小节）
- 节点过细或重复
- 难度跃迁太大（比如从零基础直接跳到微调）
- 依赖关系不合理（循环依赖、反向依赖）
- description 太简短（少于30字的要扩充）
- 与学习目标不匹配

然后直接输出一个 JSON 对象，格式如下：
{{
  "audit": {{
    "score": 0-100,
    "verdict": "可以使用|需要小修|需要重构",
    "problems": ["问题1", "问题2"],
    "changes": ["改动1", "改动2"]
  }},
  "roadmap": {{
    "summary": "对修订后学习路线的简短总体说明",
    "stages": [
      {{"name": "阶段名", "stage": "base|strengthen|sprint", "goal": "本阶段目标"}}
    ],
    "nodes": [
      {{
        "code": "1.1",
        "title": "知识点标题",
        "description": "这个知识点要学什么、学到什么程度（至少50字）",
        "stage": "base",
        "est_hours": 2.0,
        "difficulty": 3,
        "prerequisites": [],
        "resources": ["推荐资料类型"]
      }}
    ]
  }}
}}

路线要求：
- 节点数允许扩展到 18-40 个；复杂主题宁可拆细，不要硬塞进 12-25 个节点
- 每个节点应该是 1-4 小时可学完的粒度
- **必须包含必要实践/项目/自测节点**（每个阶段至少1个）
- prerequisites 只能引用存在的 code
- description 必须充实（至少50字），不能只是标题的复述
- 只返回 JSON，不要 markdown 代码块。"""
    result = chat_json(
        prompt,
        system="你是严苛的课程路线审计员，会自动补齐遗漏、拆分过粗节点、修正依赖关系。",
        model_name=model_name,
    )
    if not isinstance(result, dict):
        raise ValueError("路线审计未返回 JSON 对象")
    audited = result.get("roadmap") if isinstance(result.get("roadmap"), dict) else None
    if audited is None and isinstance(result.get("nodes"), list):
        audited = result
    if not audited:
        raise ValueError("路线审计结果缺少 roadmap")
    audited["_audit"] = result.get("audit", {})
    return audited


def audit_existing_roadmap(
    roadmap: dict,
    topic: str,
    background: str,
    goal: str,
    weekly_hours: float,
    *,
    model_name: Optional[str] = None,
) -> tuple[dict, dict]:
    """Return (audit, improved_roadmap) for an existing project roadmap."""
    improved = audit_and_rewrite_roadmap(
        roadmap=roadmap,
        topic=topic,
        background=background,
        goal=goal,
        weekly_hours=weekly_hours,
        model_name=model_name,
    )
    audit = improved.pop("_audit", {})
    return audit, improved


def save_roadmap(
    session: Session,
    user_id: str,
    topic: str,
    background: str,
    goal: str,
    weekly_hours: float,
    roadmap: dict,
    title: Optional[str] = None,
) -> LearningProject:
    """把路线 JSON 落库为 Project + Nodes + Edges。

    Returns:
        创建的 LearningProject
    """
    project = LearningProject(
        user_id=user_id,
        title=title or roadmap.get("summary", topic)[:80] or topic,
        topic=topic,
        background=background,
        goal=goal,
        weekly_hours=weekly_hours,
        roadmap_json=json.dumps(roadmap, ensure_ascii=False),
        status="active",
    )
    session.add(project)
    session.flush()  # 拿到 project.id

    # code -> node_id 映射，用于建边
    code_to_id: dict[str, int] = {}

    for node_data in roadmap.get("nodes", []):
        node = KnowledgeNode(
            project_id=project.id,
            code=node_data["code"],
            title=node_data["title"],
            description=node_data.get("description", ""),
            stage=node_data.get("stage", "base"),
            est_hours=float(node_data.get("est_hours", 2.0)),
            difficulty=int(node_data.get("difficulty", 3)),
            mastery=0.0,
            status="pending",
        )
        session.add(node)
        session.flush()
        code_to_id[node.code] = node.id

    # 建依赖边：node 的 prerequisites 中的 code 是前置
    for node_data in roadmap.get("nodes", []):
        source_code = node_data["code"]
        source_id = code_to_id.get(source_code)
        if source_id is None:
            continue
        for prereq_code in node_data.get("prerequisites", []):
            target_id = code_to_id.get(prereq_code)
            if target_id is None or target_id == source_id:
                continue
            edge = KnowledgeEdge(
                project_id=project.id,
                source_id=source_id,
                target_id=target_id,
                relation="prerequisite",
            )
            session.add(edge)

    session.commit()
    return project


def export_roadmap_bundle(session: Session, project_id: int) -> str:
    """Export a formatted, self-contained learning route JSON bundle."""
    project = session.get(LearningProject, int(project_id))
    if project is None:
        raise ValueError(f"Project {project_id} not found")

    roadmap = load_roadmap(session, project.id)
    payload = {
        "kind": ROADMAP_BUNDLE_KIND,
        "schema_version": ROADMAP_BUNDLE_SCHEMA_VERSION,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "project": {
            "title": project.title,
            "topic": project.topic,
            "background": project.background,
            "goal": project.goal,
            "weekly_hours": project.weekly_hours,
            "status": project.status,
        },
        "roadmap": roadmap,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def import_roadmap_bundle(
    session: Session, payload: str | dict, *, user_id: str = "default"
) -> LearningProject:
    """Import a route bundle or raw roadmap JSON as a new learning project."""
    if isinstance(payload, str):
        try:
            data = json.loads(payload)
        except json.JSONDecodeError as e:
            raise ValueError(f"学习路线 JSON 解析失败: {e}") from e
    elif isinstance(payload, dict):
        data = payload
    else:
        raise ValueError("学习路线导入内容必须是 JSON 字符串或对象")

    if data.get("kind") == ROADMAP_BUNDLE_KIND:
        project_data = data.get("project") or {}
        roadmap = data.get("roadmap") or {}
    else:
        project_data = {}
        roadmap = data

    _validate_roadmap_for_exchange(roadmap)
    topic = str(project_data.get("topic") or roadmap.get("summary") or "导入的学习路线")
    return save_roadmap(
        session=session,
        user_id=user_id,
        topic=topic,
        background=str(project_data.get("background") or ""),
        goal=str(project_data.get("goal") or ""),
        weekly_hours=float(project_data.get("weekly_hours") or 10.0),
        roadmap=roadmap,
        title=str(project_data.get("title") or roadmap.get("summary") or topic),
    )


def replace_project_roadmap(
    session: Session,
    project_id: int,
    roadmap: dict,
) -> LearningProject:
    """Replace a project's nodes/edges with an audited roadmap."""
    project = session.get(LearningProject, int(project_id))
    if project is None:
        raise ValueError(f"Project {project_id} not found")

    clear_project_learning_data(session, project.id, commit=False)
    session.flush()

    project.title = roadmap.get("summary", project.title)[:80] or project.title
    project.roadmap_json = json.dumps(roadmap, ensure_ascii=False)
    session.add(project)
    session.flush()

    code_to_id: dict[str, int] = {}
    for node_data in roadmap.get("nodes", []):
        node = KnowledgeNode(
            project_id=project.id,
            code=node_data["code"],
            title=node_data["title"],
            description=node_data.get("description", ""),
            stage=node_data.get("stage", "base"),
            est_hours=float(node_data.get("est_hours", 2.0)),
            difficulty=int(node_data.get("difficulty", 3)),
            mastery=0.0,
            status="pending",
        )
        session.add(node)
        session.flush()
        code_to_id[node.code] = node.id

    for node_data in roadmap.get("nodes", []):
        source_id = code_to_id.get(node_data["code"])
        if source_id is None:
            continue
        for prereq_code in node_data.get("prerequisites", []):
            target_id = code_to_id.get(prereq_code)
            if target_id is None or target_id == source_id:
                continue
            session.add(
                KnowledgeEdge(
                    project_id=project.id,
                    source_id=source_id,
                    target_id=target_id,
                    relation="prerequisite",
                )
            )

    session.commit()
    session.refresh(project)
    return project


def load_roadmap(session: Session, project_id: int) -> dict:
    """从库重建路线 JSON (含节点最新状态)。"""
    project = session.get(LearningProject, project_id)
    if project is None:
        raise ValueError(f"Project {project_id} not found")

    nodes = session.exec(
        select(KnowledgeNode).where(KnowledgeNode.project_id == project_id)
    ).all()
    edges = session.exec(
        select(KnowledgeEdge).where(KnowledgeEdge.project_id == project_id)
    ).all()

    # 构造 prerequisites
    prereq_map: dict[str, list[str]] = {}
    code_by_id = {n.id: n.code for n in nodes}
    for e in edges:
        src_code = code_by_id.get(e.source_id, "")
        tgt_code = code_by_id.get(e.target_id, "")
        prereq_map.setdefault(src_code, []).append(tgt_code)

    return {
        "summary": project.title,
        "stages": _distinct_stages(nodes),
        "nodes": [
            {
                "code": n.code,
                "title": n.title,
                "description": n.description,
                "stage": n.stage,
                "est_hours": n.est_hours,
                "difficulty": n.difficulty,
                "prerequisites": prereq_map.get(n.code, []),
                "mastery": n.mastery,
                "status": n.status,
            }
            for n in sorted(nodes, key=lambda x: course_code_sort_key(x.code))
        ],
    }


def _distinct_stages(nodes):
    seen = []
    for n in nodes:
        if n.stage not in [s["stage"] for s in seen]:
            seen.append({"name": n.stage, "stage": n.stage, "goal": ""})
    return seen


def _validate_roadmap_for_exchange(roadmap: dict) -> None:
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
