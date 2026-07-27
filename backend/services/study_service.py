"""学习业务服务层。
从 StudyWorkbenchPage 抽取所有业务逻辑，使其不依赖 Gradio 组件。
所有函数接受 db: Session 作为第一个参数，返回纯 Python 对象。
"""

from __future__ import annotations

import logging
import re
import threading
from typing import List, Optional, Tuple, Generator

from sqlmodel import Session, select

# 本地模型导入
from learning_ext.db.models import (
    KnowledgeEdge,
    KnowledgeNode,
    LearningProject,
    NodeResource,
    Task,
    NodeNote,
)

# 工具函数导入（来自 learning_ext）
from learning_ext.notes import (
    explain_term,
    fetch_preview,
    generate_resources,
    get_note,
    get_resources,
    save_note,
    save_resources_to_db,
)
from learning_ext.progress.study import is_content_valid
from learning_ext.progress.study import (
    STATUS_LEARNING,
    STATUS_MASTERED,
    STATUS_PENDING,
    STATUS_SKIPPED,
    STATUS_WEAK,
    add_node,
    generate_node_summary_to_db,
    generate_practice_lesson_to_db,
    generate_summaries_background,
    get_next_learnable_nodes,
    get_nodes_without_content,
    get_practice_task,
    get_project_progress,
    sort_nodes_by_code,
    set_node_status,
    regenerate_all_content,
)
from learning_ext.progress.audit import audit_node_content

# LLM 和记忆相关相关
from learning_ext.llm import chat
from learning_ext.feynman.service import feynman_chat, socrates_chat

logger = logging.getLogger(__name__)

# ==================== 常量定义 ====================

STATUS_LABEL = {
    STATUS_PENDING: "⏳待学",
    STATUS_LEARNING: "📖学习中",
    STATUS_MASTERED: "✅已掌握",
    "weak": "⚠️薄弱",
    STATUS_SKIPPED: "⏭跳过",
}
STAGE_NAMES = {"base": "🌱 基础", "strengthen": "💪 强化", "sprint": "🔥 冲刺"}
RESOURCE_EMPTY_MD = "*点「拉取参考资料」自动抓取本节正文引用来源*"


# ==================== A. 基础工具函数 ====================


def _build_node_header_html(node: KnowledgeNode, proj: LearningProject) -> str:
    """渲染节点标题为 HTML（大字号 + 状态徽章 + 元信息）。"""
    status_icon = STATUS_LABEL.get(node.status, node.status)
    return f"""
<div style="margin:8px 0;">
  <h2 style="margin:0 0 6px 0;color:#111827;font-size:20px;font-weight:700;">
    [{node.code}] {node.title}
  </h2>
  <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
    <span style="background:#EEF2FF;color:#4F46E5;padding:2px 10px;border-radius:12px;font-size:12px;font-weight:600;">{status_icon}</span>
    <span style="color:#6B7280;font-size:13px;">难度 {node.difficulty}/5 · 预估 {node.est_hours}h</span>
  </div>
</div>
"""


def _build_prereq_markdown(db: Session, node: KnowledgeNode) -> str:
    """构建前置知识折叠区内容。"""
    edges = db.exec(
        select(KnowledgeEdge)
        .where(KnowledgeEdge.project_id == node.project_id)
        .where(KnowledgeEdge.source_id == node.id)
    ).all()
    if not edges:
        return "*无明确前置知识*"

    prereqs = []
    for e in edges:
        target = db.get(KnowledgeNode, e.target_id)
        if target:
            icon = {
                STATUS_MASTERED: "✅",
                STATUS_LEARNING: "📖",
                STATUS_SKIPPED: "⏭",
                STATUS_PENDING: "🔒",
                "weak": "⚠️",
            }.get(target.status, "❓")
            prereqs.append(f"- {icon} **[{target.code}]** {target.title}")

    if not prereqs:
        return "*无明确前置知识*"

    done = sum(1 for p in prereqs if p.startswith("✅"))
    total = len(prereqs)
    return (
        f"**已完成 {done}/{total}**\n\n"
        + "\n".join(prereqs)
    )


def _build_progress_md(prog: dict) -> str:
    """渲染进度为 HTML 进度条 + 文字。"""
    done = prog['done']
    total = prog['total']
    pct = prog['pct']
    learning = prog['learning']
    pending = prog['pending']
    bar_color = '#10B981' if pct == 100 else ('#F59E0B' if pct >= 50 else '#4F46E5')
    return f"""
<div style="margin:8px 0;">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
    <span style="font-size:14px;font-weight:600;color:#111827;">学习进度</span>
    <span style="font-size:14px;font-weight:700;color:{bar_color};">{done}/{total} ({pct}%)</span>
  </div>
  <div style="background:#E5E7EB;border-radius:6px;height:8px;overflow:hidden;">
    <div style="background:linear-gradient(90deg,{bar_color},{bar_color}cc);height:100%;width:{pct}%;border-radius:6px;transition:width 0.5s ease;"></div>
  </div>
  <div style="font-size:12px;color:#6B7280;margin-top:4px;">
    ✅已掌握 {done} · 📖学习中 {learning} · ⏳待学 {pending}
  </div>
</div>
"""


def _render_resources_md(resources: List[NodeResource]) -> str:
    """参考资料渲染 Markdown 字符串。"""
    lines = []
    resource_icons = {
        "doc": "📄", "html": "🌐", "pdf": "📕", "video": "🎬",
        "book": "📖", "article": "📰", "tool": "🔧", "search": "🔍",
        "summary": "🧠",
    }
    for r in resources:
        if r.rtype == "summary":
            continue
        icon = resource_icons.get(r.rtype or "doc", "📄")
        lines.append(f"### {icon} {r.title}")
        lines.append(f"\n类型：`{(r.rtype or 'html').upper()}`")
        if r.description:
            lines.append(f"\n{r.description}")
        if r.preview:
            lines.append("\n已拉取正文内容，后台已保存用于审计与后续引用。")
        else:
            lines.append("\n*未能抓取到可读正文。*")
        if r.url:
            lines.append(f"\n来源：`{r.url}`")
        lines.append("\n---")
    return "\n".join(lines) if lines else "*暂无可展示参考资料。*"


def _render_practice_md(task: Optional[Task]) -> str:
    """实操课程渲染字符串。"""
    if not task or not task.description:
        return "*本节暂无实操课程。高难/实操内容会自动生成，也可以点击「🧪 生成实操课程」。*"
    return task.description


def _truncate_guide(guide: str, max_chars: int = 15000) -> str:
    """截断超长教学内容, 在章节边界截断并提示剩余可看。"""
    if len(guide) <= max_chars:
        return guide
    cut = guide.rfind("\n## ", 0, max_chars)
    if cut < max_chars * 0.5:
        cut = max_chars
    remaining = len(guide) - cut
    return (
        guide[:cut]
        + f"\n\n---\n\n> 📄 **内容较长已截断显示（剩余约 {remaining} 字）**\n"
        + f"> 完整内容已保存，可在「❓ 追问 AI」中提问查看后续部分。\n"
    )


# ==================== B. 状态加载辅助函数 ====================


def _build_nodes_data(db: Session, pid: int) -> List[dict]:
    """构建节点数据列表（供下拉框使用），返回 List[Dict]。"""
    nodes = db.exec(select(KnowledgeNode).where(KnowledgeNode.project_id == pid)).all()
    learnable_ids = {n.id for n in get_next_learnable_nodes(db, pid, limit=50)}
    done_statuses = {STATUS_MASTERED, STATUS_SKIPPED}
    result = []
    for n in sort_nodes_by_code(list(nodes)):
        result.append(
            {
                "id": n.id,
                "code": n.code,
                "title": n.title,
                "stage": n.stage,
                "status": n.status,
                "has_content": is_content_valid(n.description),
                "learnable": n.id in learnable_ids or n.status in done_statuses,
            }
        )
    return result


def _build_drop_choices(nodes_data: List[dict]) -> List[Tuple[str, str]]:
    """构建带阶段分组的 Dropdown 选项列表，返回 List[Tuple[str, str]]。"""
    choices = []
    stages_order = ["base", "strengthen", "sprint"]
    grouped: dict[str, list] = {}
    for n in nodes_data:
        grouped.setdefault(n.get("stage", "base"), []).append(n)
    for stage_key in stages_order:
        ns = grouped.get(stage_key, [])
        if not ns:
            continue
        choices.append((f"──── {STAGE_NAMES.get(stage_key, stage_key)} ────", "__stage__"))
        for n in ns:
            status = n.get("status", STATUS_PENDING)
            has_content = n.get("has_content", False)
            learnable = n.get("learnable", False)
            icon = {
                STATUS_MASTERED: "✅",
                STATUS_LEARNING: "📖",
                STATUS_SKIPPED: "⏭",
                STATUS_PENDING: "🔓" if learnable else "🔒",
            }.get(status, "🔓")
            content_mark = "📝" if has_content else "⏳"
            label = f"  {icon}{content_mark} [{n.get('code', '')}] {n.get('title', '')}"
            choices.append((label, str(n.get("id", 0))))
    return choices


def _load_env(db: Session, pid: int) -> Tuple[str, str]:
    """加载环境状态元组 (env_md, env_status_str)。"""
    env_task = db.exec(
        select(Task).where(Task.project_id == pid).where(Task.task_type == "env")
    ).first()
    if env_task:
        return env_task.description or "", (
            "✅ 环境已配置" if env_task.status == "done" else "⚠️ 环境待配置"
        )
    return "", ""


def _build_today_tasks(db: Session, project_id: int) -> str:
    """构建「今日任务」面板文本字符串（Duolingo 风格）。"""
    try:
        from learning_ext.fsrs_review.service import get_review_stats

        nodes = db.exec(
            select(KnowledgeNode).where(KnowledgeNode.project_id == project_id)
        ).all()
        total = len(nodes)
        mastered = sum(1 for n in nodes if n.status == STATUS_MASTERED)
        pending = sum(1 for n in nodes if n.status == STATUS_PENDING)
        learning = sum(1 for n in nodes if n.status == STATUS_LEARNING)

        try:
            stats = get_review_stats(db, "default", project_id=project_id)
            due_cards = stats.get('due_count', 0)
            new_cards = stats.get('new_cards', 0)
        except Exception:
            due_cards = 0
            new_cards = 0

        weak_nodes = sum(1 for n in nodes if n.status == "weak")

        lines = []
        lines.append("### 🎯 今日学习目标")
        lines.append("")

        if total > 0:
            pct = mastered / total * 100
            lines.append(f"**完成度**: {mastered}/{total} ({pct:.0f}%)")
            lines.append("")

        tasks = []
        if pending > 0:
            tasks.append(f"📖 学习新知识点（{pending} 节待学）")
        if learning > 0:
            tasks.append(f"📝 继续学习（{learning} 节学习中）")
        if due_cards > 0:
            tasks.append(f"🔄 复习卡片（{due_cards} 张到期）")
        if new_cards > 0:
            tasks.append(f"🆕 新卡片（{new_cards} 张未复习）")
        if weak_nodes > 0:
            tasks.append(f"🧠 薄弱点专项（{weak_nodes} 节需加强）")

        if tasks:
            lines.append("**建议任务**：")
            for t in tasks:
                lines.append(f"- {t}")
        else:
            lines.append("*今天没有待办任务！去「学习路线」Tab 生成一条新路线吧。*")

        lines.append("")
        lines.append("> 💡 **每日建议**：每天学 1-2 节 + 复习到期卡片，循序渐进效果最佳。")

        return "\n".join(lines)

    except Exception as e:
        logger.warning(f"[工作台] 构建今日任务失败: {e}")
        return "*计算今日任务时出错*"


# ==================== C. 核心方法 ====================


def _on_node_select(
    db: Session,
    node_id: str,
    user_id: str = "default",
) -> Tuple[
    Optional[int],
    str,
    str,
    str,
    str,
    str,
    str,
    List[dict],
    List[dict],
]:
    """「查看课程」按钮触发: 读取节点 ID, 加载教学内容。

    Returns:
        (node_id, header_html, prereq_md, guide, practice_md, note_content, res_md, chatbot_history, chatbot_history)
    """
    logger.info(f"[服务层] _on_node_select 被调用, node_id={node_id!r}")
    if not node_id or node_id == "__stage__":
        return (
            None,
            "*请选择课程开始学习*",
            "",
            "",
            "*本节暂无实操课程。*",
            "",
            RESOURCE_EMPTY_MD,
            [],
            [],
        )
    try:
        nid = int(node_id)
    except (ValueError, TypeError):
        return None, "*ID无效*", "", "", "*本节暂无实操课程。*", "", RESOURCE_EMPTY_MD, [], []

    # 读取节点信息
    node = db.get(KnowledgeNode, nid)
    if not node:
        return None, "*知识点不存在*", "", "", "*本节暂无实操课程。*", "", RESOURCE_EMPTY_MD, [], []
    proj = db.get(LearningProject, node.project_id)
    header_html = _build_node_header_html(node, proj)
    prereq_md = _build_prereq_markdown(db, node)
    guide = node.description or ""
    practice = get_practice_task(db, nid)
    practice_md = _render_practice_md(practice)
    note = get_note(db, nid, user_id=user_id)
    note_content = note.content if note else ""
    resources = get_resources(db, nid)
    res_md = (
        _render_resources_md(resources)
        if resources
        else _ensure_resources_background(db, nid, node.project_id, user_id)
    )
    topic = proj.topic if proj else ""

    # ---- 主动记忆提醒 ----
    memory_hint = ""
    try:
        from learning_ext.memory.service import MemoryService
        from learning_ext.memory.provider import SQLiteMemoryProvider
        from ktem.db.engine import engine as _engine

        svc = MemoryService(SQLiteMemoryProvider(_engine))
        mems = svc.search(user_id, node.title, limit=3)
        if mems:
            related = [m.content for m in mems[:2]]
            memory_hint = (
                "\n\n> 🧠 **记忆激活**: 你之前学过相关内容\n"
                + "\n".join(f"- {r}" for r in related)
            )
    except Exception:
        pass

    # ---- 异步确保课程内容 ----
    if is_content_valid(guide):
        guide = _truncate_guide(guide)
        if memory_hint:
            guide = memory_hint + "\n\n---\n\n" + guide
    else:
        guide = "⏳ 本节教学内容正在生成中，请稍候..."
        threading.Thread(
            target=_async_generate_content,
            args=(nid, topic, memory_hint),
            daemon=True,
            name=f"le-async-gen-{nid}",
        ).start()

    # 恢复对话历史
    chatbot_history = []
    try:
        from learning_ext.memory.conversation import ConversationService
        from ktem.db.engine import engine as _engine

        chatbot_history = ConversationService(_engine).resume_session(
            user_id, node.project_id, nid, mode="chat", limit=50
        )
    except Exception:
        pass

    return nid, header_html, prereq_md, guide, practice_md, note_content, res_md, chatbot_history, chatbot_history


# ==================== D. 导航与状态操作 ====================


def _get_prev_next_nodes(
    db: Session, project_id: int, current_node_id: int
) -> Tuple[Optional[int], Optional[int]]:
    """获取当前节点的上一个和下一个节点。"""
    nodes = db.exec(select(KnowledgeNode).where(KnowledgeNode.project_id == project_id)).all()
    nodes = sort_nodes_by_code(list(nodes))
    ids = [n.id for n in nodes]
    if current_node_id not in ids:
        return None, None
    idx = ids.index(current_node_id)
    prev = nodes[idx - 1].id if idx > 0 else None
    nxt = nodes[idx + 1].id if idx < len(nodes) - 1 else None
    return prev, nxt


def _navigate_node(
    db: Session,
    project_id: int,
    current_node_id: int,
    direction: str = "next",
) -> Tuple[
    Optional[int],
    str,
    str,
    str,
    str,
    str,
    str,
    List[dict],
    List[dict],
]:
    """导航到上一个/下一个节点。"""
    if not project_id or not current_node_id:
        return tuple(None for _ in range(9))
    try:
        pid = int(project_id)
        nid = int(current_node_id)
        prev, nxt = _get_prev_next_nodes(db, pid, nid)
        target_id = nxt if direction == "next" else prev
        if target_id is None:
            return (
                current_node_id,
                "*请选择课程开始学习*",
                "",
                "*没有更多节点了*",
                "",
                RESOURCE_EMPTY_MD,
                [],
                [],
            )
        prev_summary = ""
        cur_node = db.get(KnowledgeNode, nid)
        if cur_node and cur_node.description:
            desc = cur_node.description.strip()
            preview = desc[:300] if len(desc) > 300 else desc
            prev_summary = (
                f"\n> 📌 **上节回顾** [{cur_node.code}] {cur_node.title}\n"
                f"> {preview}...\n\n---\n"
            )
        result = _on_node_select(db, str(target_id))
        if prev_summary and len(result) >= 4 and result[3]:
            updated_guide = prev_summary + result[3]
            result_list = list(result)
            result_list[3] = updated_guide
            return tuple(result_list)
        return result
    except Exception as e:
        logger.exception("节点导航失败")
        return tuple(None for _ in range(9))


def _set_status(
    db: Session, node_id: int, status: str, user_id: str = "default"
) -> Tuple[str, str, List[dict]]:
    """设置节点状态（学习/掌握/跳过）。

    Returns:
        (message, progress_md, course_dropdown_choices)
    """
    if not node_id:
        return "⚠️ 请先选择知识点", "", []
    try:
        nid = int(node_id)
        node = set_node_status(db, nid, status)
        pid = node.project_id
        proj = db.get(LearningProject, pid)
        topic = proj.topic if proj else ""
        if status == STATUS_MASTERED:
            pending = get_nodes_without_content(db, pid, limit=3)
            pids = [n.id for n in pending if n.id != nid]
            if pids:
                generate_summaries_background(pid, topic, pids)
        prog = get_project_progress(db, pid)
        progress_md = _build_progress_md(prog)
        nodes_data = _build_nodes_data(db, pid)
        course_c = _build_drop_choices(nodes_data)
        if status == STATUS_MASTERED:
            msg = "🎉 已掌握！下一节内容正在后台生成。"
        elif status == STATUS_LEARNING:
            msg = "📖 已标记学习中。"
        else:
            msg = "⏭ 已跳过。"
        return msg, progress_md, course_c
    except Exception as e:
        return f"❌ {e}", "", []


# ==================== E. CRUD 操作 ====================


def _add_node(
    db: Session,
    project_id: int,
    title: str,
    desc: str,
    stage: str,
    code: str,
    difficulty: int,
    hours: float,
    user_id: str = "default",
) -> Tuple[str, List[dict], str]:
    """添加课程 (不含 AI 教学内容)。"""
    if not project_id:
        return "⚠️ 请先选择项目", [], ""
    if not title or not title.strip():
        return "⚠️ 请输入课程标题", [], ""
    try:
        node = add_node(
            db,
            int(project_id),
            title.strip(),
            description=desc or "",
            stage=stage or "base",
            code=code or "",
            difficulty=difficulty or 3,
            est_hours=hours or 2,
        )
        pid = int(project_id)
        nodes_data = _build_nodes_data(db, pid)
        course_c = _build_drop_choices(nodes_data)
        prog = get_project_progress(db, pid)
        progress_md = _build_progress_md(prog)
        return (
            f"✅ 已添加课程 [{node.code}] {node.title}。可选中它后点「🔄 重新生成本节」让 AI 生成教学内容。",
            course_c,
            progress_md,
        )
    except Exception as e:
        return f"❌ 添加失败: {e}", [], []


def _add_node_with_ai(
    db: Session,
    project_id: int,
    title: str,
    desc: str,
    stage: str,
    code: str,
    difficulty: int,
    hours: float,
    user_id: str = "default",
) -> Tuple[str, List[dict], str]:
    """添加课程并立即用 AI 生成教学内容。"""
    if not project_id:
        return "⚠️ 请先选择项目", [], ""
    if not title or not title.strip():
        return "⚠️ 请输入课程标题", [], ""
    try:
        node = add_node(
            db,
            int(project_id),
            title.strip(),
            description=desc or "",
            stage=stage or "base",
            code=code or "",
            difficulty=difficulty or 3,
            est_hours=hours or 2,
        )
        nid = node.id
        pid = int(project_id)
        proj = db.get(LearningProject, pid)
        topic = proj.topic if proj else ""
        ok = generate_node_summary_to_db(nid, topic)
        nodes_data = _build_nodes_data(db, pid)
        course_c = _build_drop_choices(nodes_data)
        prog = get_project_progress(db, pid)
        progress_md = _build_progress_md(prog)
        if ok:
            msg = f"✅ 已添加课程 [{node.code}] {node.title} 并生成完整教学内容！"
        else:
            msg = f"✅ 已添加课程 [{node.code}] {node.title}，教学内容生成失败，可后续重试。"
        return msg, course_c, progress_md
    except Exception as e:
        return f"❌ 失败: {e}", [], []


def _save_note(
    db: Session, node_id: int, project_id: int, content: str, user_id: str = "default"
) -> str:
    """保存笔记。"""
    if not node_id:
        return "⚠️ 请先选择知识点"
    try:
        save_note(db, int(node_id), int(project_id), content, user_id=user_id)
        return "✅ 笔记已保存"
    except Exception as e:
        return f"❌ {e}"


def _gen_practice_lesson(
    db: Session, node_id: int, project_id: int, user_id: str = "default"
) -> Tuple[str, str]:
    """生成实操课程。"""
    if not node_id:
        return "*请先选择知识点*", "⚠️ 请先选择知识点"
    try:
        node = db.get(KnowledgeNode, int(node_id))
        proj = db.get(LearningProject, int(project_id)) if project_id else None
        topic = proj.topic if proj else ""
        ok = generate_practice_lesson_to_db(int(node_id), topic, force=True)
        if not ok:
            return "*生成失败，请稍后重试。*", "❌ 生成失败"
        task = get_practice_task(db, int(node_id))
        return _render_practice_md(task), "✅ 已生成实操课程"
    except Exception as e:
        return f"*生成失败: {e}*", f"❌ {e}"


def _gen_resources(
    db: Session, node_id: int, project_id: int, user_id: str = "default"
) -> Tuple[str, str]:
    """生成参考资料（同步版本）。"""
    if not node_id:
        return "*请先选择知识点*", "⚠️ 请先选择知识点"
    try:
        node = db.get(KnowledgeNode, int(node_id))
        proj = db.get(LearningProject, int(project_id)) if project_id else None
        topic = proj.topic if proj else ""
        items = generate_resources(node, topic)
        saved = save_resources_to_db(db, int(node_id), int(project_id), items)
        res_md = _render_resources_md(saved)
        pulled = len(saved)
        if pulled == 0:
            return res_md, "⚠️ 未拉取到可展示参考资料"
        return res_md, f"✅ 已拉取 {pulled} 份参考资料"
    except Exception as e:
        return f"*生成失败: {e}*", f"❌ {e}"


def _preview_resource(url: str) -> str:
    """预览单个 URL 正文。"""
    if not url or not url.strip():
        return "*请输入 URL*"
    return fetch_preview(url.strip())


def _do_explain(term: str, node_id: Optional[int], db: Session) -> str:
    """划词解释。"""
    try:
        node = db.get(KnowledgeNode, node_id) if node_id else None
        proj = db.get(LearningProject, node.project_id) if node else None
        topic = proj.topic if proj else ""
        if not node:
            return f"**{term}**: 请先选择一个知识点, 以获得基于上下文的解释。"
        result = explain_term(term, node, topic)
        return f"### 🔍 {term}\n\n{result}"
    except Exception as e:
        return f"❌ 解释失败: {e}"


def _append_last_assistant_to_node(
    db: Session, node_id: int, history: List[dict], user_id: str = "default"
) -> Tuple[str, str]:
    """将对话历史并入正文。返回 (updated_content, status_message)。"""
    if not node_id:
        return "", "⚠️ 请先选择知识点"
    user_question = ""
    assistant_reply = ""
    for item in reversed(history or []):
        role = item.get("role")
        content = (item.get("content") or "").strip()
        if role == "assistant" and content and not assistant_reply:
            assistant_reply = content
            continue
        if role == "user" and content and assistant_reply:
            user_question = content
            break
    if not assistant_reply:
        return "", "⚠️ 还没有可并入正文的 AI 助教回答"
    supplement = _build_ai_supplement_markdown(user_question, assistant_reply)
    try:
        node = db.get(KnowledgeNode, node_id)
        if not node:
            return "", "⚠️ 知识点不存在"
        current = (node.description or "").rstrip()
        node.description = f"{current}\n\n{supplement}" if current else supplement
        db.add(node)
        db.commit()
        updated = node.description
        return updated, "✅ 已并入本节正文末尾，原内容未改动"
    except Exception as e:
        return "", f"❌ 并入失败: {e}"


def _persist_chat(
    node_id: Optional[int],
    user_msg: str,
    reply: str,
    user_id: str = "default",
    mode: str = "chat",
    db: Optional[Session] = None,
) -> None:
    """后台线程持久化对话到 DB。"""
    nid = int(node_id) if node_id else None

    def _worker():
        try:
            from learning_ext.memory.conversation import ConversationService
            from ktem.db.engine import engine as _engine

            svc = ConversationService(_engine)
            pid = None
            try:
                if db is not None:
                    proj = db.exec(
                        select(LearningProject).order_by(
                            LearningProject.id.desc()
                        ).limit(1)
                    ).first()
                    if proj:
                        pid = proj.id
            except Exception:
                pass

            sid = None
            try:
                sessions = svc.list_sessions(user_id, project_id=pid, mode=mode)
                if sessions:
                    sid = sessions[0].id
            except Exception:
                pass

            if sid is None and pid is not None:
                try:
                    sess = svc.create_session(
                        user_id, mode, pid, nid,
                        title=f"节点 #{nid}" if nid else "",
                    )
                    sid = sess.id
                except Exception:
                    pass

            if sid is not None:
                svc.async_add_message(sid, "user", user_msg)
                svc.async_add_message(sid, "assistant", reply)
        except Exception:
            logger.warning("[memory] 对话持久化失败", exc_info=True)

    threading.Thread(target=_worker, daemon=True, name=f"le-persist-{nid or 'unknown'}").start()


def _extract_memories_bg(
    node_id: Optional[int],
    user_msg: str,
    reply: str,
    history: Optional[List[dict]],
    user_id: str = "default",
) -> None:
    """后台线程分析对话，提取记忆。"""
    nid = int(node_id) if node_id else None

    def _worker():
        import time
        time.sleep(30)
        try:
            from learning_ext.memory.service import MemoryService
            from learning_ext.memory.provider import SQLiteMemoryProvider
            from ktem.db.engine import engine as _engine

            svc = MemoryService(SQLiteMemoryProvider(_engine))
            recent = (history or [])[-6:] + [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": reply},
            ]
            query = f"{user_msg} {reply}"
            mems = svc.search(user_id, query, limit=3)
        except Exception:
            logger.warning("[memory] 对话记忆提取失败", exc_info=True)

    threading.Thread(target=_worker, daemon=True, name=f"le-extract-{nid or 'unknown'}").start()


# ==================== F. 聊天相关 ====================


def _chat_send(
    db: Session,
    message: str,
    node_id: Optional[int],
    history: Optional[List[dict]],
    chat_mode: str = "chat",
    show_chain: bool = False,
    user_id: str = "default",
) -> Generator[Tuple[List[dict], str, List[dict], str, Any, str], None, None]:
    """核心聊天回复生成器。"""
    if not message or not message.strip():
        yield history or [], "", history or [], "", None, ""
        return

    user_msg = message.strip()
    new_history = (history or []) + [{"role": "user", "content": user_msg}]
    yield new_history, "", new_history, "", None, ""

    mem_hint = ""
    try:
        node = db.get(KnowledgeNode, int(node_id)) if node_id else None
        proj = db.get(LearningProject, node.project_id) if node else None

        if chat_mode == "multiagent" and node is not None:
            try:
                result = multi_agent_chat(
                    user_msg, node, proj.topic if proj else "",
                )
                chain = result.get("chain", [])
                final_reply = result.get("final", "")
                if chain and show_chain:
                    chain_md = "### 🤖 Agent 思考过程\n"
                    for step in chain:
                        role_icon = {
                            "planner": "📋", "teacher": "📚",
                            "critic": "🔍", "tutor": "💬",
                        }.get(step["role"], "🤖")
                        output_preview = (step["output"] or "")[:300]
                        chain_md += f"\n---\n#### {role_icon} **{step['role']}**\n\n{output_preview}"
                    reply = chain_md + f"\n\n---\n\n{final_reply}"
                else:
                    reply = final_reply
            except Exception as e:
                logger.warning(f"MultiAgent 失败，降级为普通对话: {e}")
                reply = _single_agent_reply(db, node, proj, user_msg, mem_ctx="", uid=user_id)
        elif chat_mode == "feynman" and node is not None:
            try:
                reply = feynman_chat(
                    node_title=node.title,
                    node_description=(node.description or "")[:500],
                    user_message=user_msg,
                    history=history or [],
                )
                final_history = new_history + [{"role": "assistant", "content": reply}]
                yield final_history, "", final_history, "", "结束费曼总结", "💡 解释完知识点后，点击「结束费曼」让 AI 总结你的薄弱点。"
                return
            except Exception as e:
                logger.warning(f"费曼对话失败: {e}")
                reply = f"❌ 费曼对话失败: {e}"
        elif chat_mode == "socrates" and node is not None:
            try:
                reply = socrates_chat(
                    node_title=node.title,
                    node_description=(node.description or "")[:500],
                    user_message=user_msg,
                    history=history or [],
                )
            except Exception as e:
                logger.warning(f"苏格拉底对话失败: {e}")
                reply = f"❌ 苏格拉底对话失败: {e}"
        else:
            try:
                from learning_ext.memory.service import MemoryService
                from learning_ext.memory.provider import SQLiteMemoryProvider
                from ktem.db.engine import engine as _engine

                svc = MemoryService(SQLiteMemoryProvider(_engine))
                mem_ctx = svc.build_context_for_chat(
                    user_id, node_title=node.title if node else "",
                    node_description=(node.description or "")[:500] if node else "",
                )
                if mem_ctx:
                    lines = [l for l in mem_ctx.split("\n") if l.startswith("- [")]
                    if lines:
                        mem_hint = f"🧠 已加载 {len(lines)} 条学习记忆"
            except Exception:
                mem_ctx = ""
            reply = _single_agent_reply(db, node, proj, user_msg, mem_ctx, uid=user_id)

        final_history = new_history + [{"role": "assistant", "content": reply}]
        yield final_history, mem_hint, final_history, "", None, ""
        _persist_chat(node_id, user_msg, reply, user_id=user_id, mode=chat_mode)
        _extract_memories_bg(node_id, user_msg, reply, history or [], user_id=user_id)

    except Exception as e:
        logger.exception("_chat_send 失败")
        err = new_history + [{"role": "assistant", "content": f"❌ 出错了: {e}"}]
        yield err, mem_hint, err, "", None, ""


def _single_agent_reply(
    db: Session,
    node: Optional[KnowledgeNode],
    proj: Optional[LearningProject],
    user_msg: str,
    mem_ctx: str,
    uid: str = "default",
) -> str:
    """单 Agent 答疑回复。"""
    ctx = ""
    if node:
        ctx = (
            f"【学习主题】{proj.topic if proj else ''}\n"
            f"【当前知识点】{node.title} ({node.code})\n"
            f"【教学内容摘要】\n{(node.description or '')[:2000]}\n\n"
        )
    ctx += "【学习者最新消息】" + user_msg + "\n\n请基于当前知识点教学内容回答。如教学内容有误或需补充, 明确指出。Markdown, 500字内。"
    return chat(
        ctx,
        system="你是耐心的学习助教。基于学习者正在学习的知识点和教学内容, 解答疑问、纠正误解、补充知识。",
        temperature=0.4,
    )


def _feynman_finish(
    db: Session,
    node_id: Optional[int],
    project_id: int,
    history: List[dict],
    user_id: str = "default",
) -> str:
    """费曼对话结束，从对话历史中提取记忆。"""
    if not history:
        return "⚠️ 还没有对话记录"
    try:
        from learning_ext.memory.extractor import extract_from_feynman_finish
        from learning_ext.memory.service import MemoryService
        from learning_ext.memory.provider import SQLiteMemoryProvider
        from ktem.db.engine import engine as _engine

        svc = MemoryService(SQLiteMemoryProvider(_engine))
        count = extract_from_feynman_finish(
            svc, user_id, history,
            node_title=f"节点 #{node_id}" if node_id else "",
        )
        return f"✅ 已分析对话并提取 {count} 条学习记忆，下次出题/复习会更有针对性。"
    except Exception as e:
        logger.exception("费曼总结失败")
        return f"❌ 总结失败: {e}"


def _build_ai_supplement_markdown(user_question: str, assistant_reply: str) -> str:
    """构建 AI 补充内容的 Markdown 格式。"""
    lines = [
        "---",
        "",
        "## AI 助教补充",
    ]
    if user_question:
        lines.extend(["", f"> 学习者追问：{user_question}"])
    lines.extend(["", assistant_reply.strip()])
    return "\n".join(lines)


# ==================== G. 其他 ====================


def _async_generate_content(node_id: int, topic: str, memory_hint: str) -> None:
    """后台线程：异步生成教学内容。"""
    try:
        from ktem.db.engine import engine as _engine
        from learning_ext.memory.conversation import ConversationService

        with Session(_engine) as s:
            ok = generate_node_summary_to_db(node_id, topic)
            if not ok:
                logger.warning(f"[后台] 内容生成失败 (node {node_id})")
                return

            node = s.get(KnowledgeNode, node_id)
            if not node:
                return

            proj = s.get(LearningProject, node.project_id)
            guide = node.description or ""
            guide = _truncate_guide(guide)
            if memory_hint:
                guide = memory_hint + "\n\n---\n\n" + guide

            header_html = _build_node_header_html(node, proj)
            prereq_md = _build_prereq_markdown(s, node)

            chatbot_history = []
            try:
                chatbot_history = ConversationService(_engine).resume_session(
                    "default", node.project_id, node_id, mode="chat", limit=50
                )
            except Exception:
                pass

            logger.info(f"[后台] 内容生成完成 (node {node_id}), guide长度={len(guide)}")
    except Exception as e:
        logger.exception(f"[后台] 内容生成异常 (node {node_id}): {e}")


def _ensure_resources_background(
    db: Session,
    node_id: int,
    project_id: int,
    user_id: str = "default",
) -> str:
    """确保参考资料在线程中生成（不阻塞）。"""
    try:
        existing = get_resources(db, node_id)
        if existing:
            return _render_resources_md(existing)
    except Exception:
        return RESOURCE_EMPTY_MD

    def _worker():
        try:
            node = db.get(KnowledgeNode, node_id)
            proj = db.get(LearningProject, project_id) if project_id else None
            if not node:
                return
            topic = proj.topic if proj else ""
            items = generate_resources(node, topic)
            save_resources_to_db(db, node_id, project_id, items)
        except Exception as e:
            logger.warning(f"自动拉取参考资料失败 (node {node_id}): {e}")

    threading.Thread(
        target=_worker,
        daemon=True,
        name=f"le-resources-{node_id}",
    ).start()
    return "⏳ 正在自动拉取参考资料，稍后刷新本节即可查看。"


def _preview_env(project_id: int, db: Session) -> Tuple[str, str]:
    """预览环境清单（简化版服务函数）。"""
    if not project_id:
        return "*请先选择项目*", "⚠️ 请先选择项目"
    try:
        pid = int(project_id)
        env_task = db.exec(
            select(Task)
            .where(Task.project_id == pid)
            .where(Task.task_type == "env")
        ).first()
        if not env_task or not env_task.description:
            return (
                "*该项目暂无环境配置清单，请先在「🎯 学习路线」保存项目。*",
                "⚠️ 无环境清单",
            )
        return env_task.description, "✅ 环境清单已加载"
    except Exception as e:
        logger.exception("预览环境失败")
        return f"*预览失败: {e}*", f"❌ {e}"


def _regen_current_node(db: Session, node_id: int, project_id: int) -> Tuple[str, str, str, str]:
    """重新生成本节教学内容（普通函数）。"""
    if not node_id:
        return "⚠️ 请先选择知识点", "", "", ""
    try:
        nid = int(node_id)
        proj = db.get(LearningProject, int(project_id)) if project_id else None
        topic = proj.topic if proj else ""
        ok = generate_node_summary_to_db(nid, topic, force=True)
        if not ok:
            return "❌ 生成失败", "", "", ""
        node = db.get(KnowledgeNode, nid)
        proj = db.get(LearningProject, node.project_id)
        header_html = _build_node_header_html(node, proj)
        prereq_md = _build_prereq_markdown(db, node)
        guide = node.description or ""
        return "✅ 已重新生成", header_html, prereq_md, guide
    except Exception as e:
        return f"❌ {e}", "", "", ""


def _audit_current_node(db: Session, node_id: int) -> str:
    """审计当前教材是否完整全面。"""
    if not node_id:
        return "⚠️ 请先选择知识点"
    try:
        return audit_node_content(db, int(node_id))
    except Exception as e:
        return f"❌ 审计失败: {e}"


def _regen_all(db: Session, project_id: Optional[int], force: bool = False) -> str:
    """批量重新生成所有内容。"""
    try:
        result = regenerate_all_content(project_id=project_id, force=force)
        scope = f"项目#{project_id}" if project_id else "所有项目"
        mode = "强制重生成" if force else "补全"
        return f"📦 **{mode}** {scope}: 排队{result['queued']}节, 跳过{result['skipped']}节。后台生成中。"
    except Exception as e:
        return f"❌ {e}"


def apply_env(project_id: int, db: Session) -> str:
    """应用环境配置标记为完成。"""
    if not project_id:
        return "⚠️ 请先选择项目"
    try:
        t = db.exec(
            select(Task)
            .where(Task.project_id == int(project_id))
            .where(Task.task_type == "env")
        ).first()
        if t:
            t.status = "done"
            db.add(t)
            db.commit()
        return "✅ 环境已配置"
    except Exception as e:
        return f"❌ {e}"


def load_workbench_state(
    db: Session,
    project_id: Optional[int] = None,
    node_id: Optional[int] = None,
    user_id: str = "default",
) -> dict:
    """加载工作台面状态的入口函数（用于 API 层调用）。"""
    if not project_id:
        return {"error": "请指定项目 ID"}

    proj = db.get(LearningProject, project_id)
    if not proj:
        return {"error": "项目不存在"}

    nodes_data = _build_nodes_data(db, project_id)
    course_c = _build_drop_choices(nodes_data)
    prog = get_project_progress(db, project_id)
    progress_md = _build_progress_md(prog)
    env_md, env_status = _load_env(db, project_id)
    today_tasks = _build_today_tasks(db, project_id)

    result = {
        "project": {
            "id": project_id,
            "title": proj.title,
            "topic": proj.topic,
        },
        "courses": {
            "all_nodes": nodes_data,
            "dropdown_choices": course_c,
        },
        "progress": progress_md,
        "env_status": env_status,
        "today_tasks": today_tasks,
    }

    if node_id:
        node = db.get(KnowledgeNode, node_id)
        if not node:
            result["error"] = "节点不存在"
        else:
            result["current_node"] = {
                "id": node.id,
                "code": node.code,
                "title": node.title,
                "description": node.description or "",
            }

    return result