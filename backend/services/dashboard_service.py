"""Dashboard 业务逻辑服务层。

从 DashboardPage 抽取所有业务方法，适配 Session 参数，返回纯 Python 对象/Plotly Figure，
不包含 Gradio 组件。
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import plotly.graph_objects as go
from sqlalchemy.orm import Session
from sqlmodel import select

from learning_ext.db.models import KnowledgeEdge, KnowledgeNode, LearningProject
from learning_ext.daily_report.service import generate_daily_report
from learning_ext.exporter.service import export_anki_apkg, export_markdown, export_progress_report
from learning_ext.memory.provider import CATEGORY_EXPIRY, MemoryProvider, SQLiteMemoryProvider
from learning_ext.progress.audit import audit_node_content
from learning_ext.project_ops import delete_project
from learning_ext.progress.study import regenerate_all_content
from learning_ext.path_generator import (
    audit_existing_roadmap,
    load_roadmap,
    replace_project_roadmap,
)
from learning_ext.observability.metrics import MetricsCollector
from learning_ext.audit.service import get_audit_history
from learning_ext.errors.service import get_error_attempts, get_error_stats
from learning_ext.dashboard.service import build_dashboard_data

logger = logging.getLogger(__name__)


def _parse_project_id(project_id: Any) -> int | None:
    """解析项目 ID 为整数或 None。"""
    if project_id in (None, "", 0):
        return None
    try:
        return int(project_id)
    except (TypeError, ValueError):
        return None


def _load_dashboard(session: Session, project_id: int | None = None) -> dict:
    """加载看板数据，返回包含所有字段的字典。"""
    pid = _parse_project_id(project_id)
    if pid is None:
        return _empty_dashboard_outputs()
    return _dashboard_outputs(session, pid, "")


def _dashboard_outputs(session: Session, project_id: int, status: str) -> dict:
    """构建看板所有返回值的字典（metrics, heatmap, gantt, report, status...）。"""
    error_stats = {}
    try:
        error_stats = get_error_stats(session, user_id="default", project_id=project_id)
    except Exception:
        pass

    data = build_dashboard_data(session, project_id=project_id)
    data["metrics"]["error_count"] = error_stats.get("total", 0)
    gantt_fig = _build_gantt_cached(session, project_id, data.get("_nodes"), data.get("_edges"))

    return {
        "projects": data["projects"],
        "project_id": data["project_id"],
        "metrics": data["metrics"],
        "status_counts": data["status_counts"],
        "heatmap": data["heatmap"],
        "gantt_fig": gantt_fig,
        "latest_report": data["latest_report"],
        "status": status,
    }


def _empty_dashboard_outputs() -> dict:
    """未选择项目时的空状态返回（纯 Python 对象，不含 Gradio 组件）。"""
    empty_metrics = {"total_nodes": 0, "mastered_nodes": 0, "avg_mastery": 0.0, "week_minutes": 0,
                     "due_cards": 0, "total_cards": 0, "error_count": 0}
    fig_empty = go.Figure()
    fig_empty.add_annotation(text="请选择一个项目查看看板", xref="paper", yref="paper",
                             x=0.5, y=0.5, showarrow=False, font=dict(size=15, color="#9CA3AF"))
    fig_empty.update_layout(height=200, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    gantt_empty = go.Figure()
    gantt_empty.add_annotation(text="请先选择一个项目", xref="paper", yref="paper",
                               x=0.5, y=0.5, showarrow=False, font=dict(size=15, color="#9CA3AF"))
    gantt_empty.update_layout(height=160, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return {
        "projects": [],
        "project_id": None,
        "metrics": empty_metrics,
        "status_counts": {"mastered": 0, "learning": 0, "weak": 0, "pending": 0, "skipped": 0},
        "heatmap": [],
        "gantt_fig": gantt_empty,
        "latest_report": "*请先选择一个项目*",
        "status": "",
    }


def _render_metrics(metrics: dict) -> str:
    """渲染指标 HTML 字符串。"""
    avg_mastery = metrics["avg_mastery"] * 100
    error_count = metrics.get("error_count", 0)
    return f'''
<div style="display:grid;grid-template-columns:repeat(6,minmax(110px,1fr));gap:12px;margin:12px 0;">
  <div class="le-metric"><span class="val">{metrics["total_nodes"]}</span><span class="lbl">知识点总数</span></div>
  <div class="le-metric"><span class="val">{metrics["mastered_nodes"]}</span><span class="lbl">已掌握</span></div>
  <div class="le-metric"><span class="val">{avg_mastery:.0f}%</span><span class="lbl">平均掌握度</span></div>
  <div class="le-metric"><span class="val">{metrics["week_minutes"]:.0f}</span><span class="lbl">近 7 天分钟</span></div>
  <div class="le-metric"><span class="val">{metrics["due_cards"]}/{metrics["total_cards"]}</span><span class="lbl">到期卡片</span></div>
  <div class="le-metric"><span class="val">{error_count}</span><span class="lbl">累计错题</span></div>
</div>
'''


def _render_status(status_counts: dict) -> str:
    """渲染状态列表 Markdown 字符串。"""
    labels = {"mastered": "✅ 已掌握", "learning": "📖 学习中", "weak": "⚠️ 薄弱", "pending": "⏳ 待学", "skipped": "⏭ 跳过"}
    return "\n".join(f"- {labels[key]}:**{status_counts.get(key, 0)}**"
                     for key in ["mastered", "learning", "weak", "pending", "skipped"])


def _build_heatmap(rows: list[dict]) -> go.Figure:
    """构建学习热力图，返回 plotly Figure 对象。"""
    fig = go.Figure(data=[go.Bar(x=[row["date"] for row in rows], y=[row["minutes"] for row in rows], marker_color="#4F46E5")])
    fig.update_layout(height=280, margin=dict(l=24, r=12, t=10, b=30), yaxis_title="分钟", xaxis_title="",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig


def _build_gantt_cached(session: Session, project_id: int | None, cached_nodes=None, cached_edges=None) -> go.Figure:
    """构建甘特图，优先使用缓存数据避免重复 DB 访问，返回 plotly Figure 对象。"""
    if project_id is None:
        fig = go.Figure()
        fig.add_annotation(text="请先选择一个项目", xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False,
                           font=dict(size=16, color="#999"))
        return fig
    nodes = cached_nodes or list(session.exec(select(KnowledgeNode).where(KnowledgeNode.project_id == project_id)).all())
    edges = cached_edges or list(session.exec(select(KnowledgeEdge).where(KnowledgeEdge.project_id == project_id)).all())
    if not nodes:
        fig = go.Figure()
        fig.add_annotation(text="该项目暂无知识点", xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False,
                           font=dict(size=14, color="#999"))
        return fig
    status_colors = {"mastered": "#10B981", "learning": "#4F46E5", "reviewing": "#06B6D4", "weak": "#EF4444",
                     "pending": "#D1D5DB", "skipped": "#9CA3AF"}
    stages_order = ["base", "strengthen", "sprint"]
    stage_icons = {"base": "🌱", "strengthen": "💪", "sprint": "🔥"}
    y_labels = []
    label_to_idx = {}
    x_starts = []
    x_durations = []
    x_colors = []
    x_texts = []
    total_hours = sum(n.est_hours for n in nodes)
    if total_hours == 0:
        total_hours = 1
    for node in sorted(nodes, key=lambda n: (n.code, n.stage)):
        stage_icon = stage_icons.get(node.stage, "")
        label = f"{stage_icon} [{node.code}] {node.title}"
        idx = len(y_labels)
        y_labels.append(label)
        label_to_idx[label] = idx
        duration = max(node.est_hours / total_hours * 100, 2)
        x_starts.append(0)
        x_durations.append(duration)
        x_colors.append(status_colors.get(node.status, "#D1D5DB"))
        x_texts.append(f"{node.title}\\n{node.status} | 掌握度{node.mastery:.0%}")
    fig = go.Figure()
    fig.add_trace(go.Bar(y=y_labels, x=x_durations, orientation='h', marker_color=x_colors, text=x_texts,
                         hoverinfo='text', textposition='inside', insidetextanchor='middle',
                         hoverlabel=dict(bgcolor="white", font_size=12)))
    by_id = {n.id: n for n in nodes}
    shapes = []
    for edge in edges:
        src = by_id.get(edge.source_id)
        tgt = by_id.get(edge.target_id)
        if not src or not tgt:
            continue
        try:
            src_label = f"{stage_icons.get(src.stage, '')} [{src.code}] {src.title}"
            tgt_label = f"{stage_icons.get(tgt.stage, '')} [{tgt.code}] {tgt.title}"
            src_idx = label_to_idx[src_label]
            tgt_idx = label_to_idx[tgt_label]
            shapes.append(dict(type="line", x0=100, y0=src_idx, x1=0, y1=tgt_idx,
                               line=dict(color="#999", width=0.5, dash="dot"), xref="x+paper", yref="y"))
        except ValueError:
            pass
    fig.update_layout(height=max(len(nodes) * 28, 200), margin=dict(l=160, r=12, t=10, b=30),
                      yaxis=dict(title="", autorange="reversed", showgrid=False, showticklabels=True),
                      xaxis=dict(title="学习进度占比 (%)", showgrid=False),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", shapes=shapes, dragmode=False)
    return fig


def _generate_daily_report(session: Session, project_id: int) -> str:
    """调用 daily_report.service 生成日报，返回报告内容字符串。"""
    try:
        report = generate_daily_report(session, user_id="default", project_id=project_id)
        return report.content
    except Exception as e:
        logger.exception("日报生成失败")
        return f"*生成失败: {e}*"


def _load_quality_trend(session: Session, project_id: int | None) -> go.Figure:
    """加载质量趋势图，返回 plotly Figure 对象。"""
    fig = go.Figure()
    if project_id is None:
        fig.add_annotation(text="请先选择一个项目", xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False,
                           font=dict(size=14, color="#999"))
        return fig
    try:
        logs = get_audit_history(session=session, project_id=project_id)
        if not logs:
            fig.add_annotation(text="暂无审计记录，请在工作台对节点执行审计", xref="paper", yref="paper",
                               x=0.5, y=0.5, showarrow=False, font=dict(size=12, color="#999"))
            return fig
        dates = [l.created_at.strftime("%m-%d %H:%M") for l in logs]
        scores = [l.score or 0 for l in logs]
        fig.add_trace(go.Scatter(x=dates, y=scores, mode="lines+markers", marker_color="#F59E0B", name="评分"))
        fig.update_layout(height=250, margin=dict(l=40, r=12, t=10, b=40), xaxis_title="审计时间",
                          yaxis_title="评分 (0-100)", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          yaxis=dict(range=[0, 110]))
    except Exception:
        logger.exception("质量趋势加载失败")
    return fig


def _load_health() -> str:
    """加载系统健康状态，返回 HTML/Markdown 字符串。"""
    try:
        m = MetricsCollector()
        h = m.get_health_status()
        return f"**\\u1f4b6 系统健康状态**\\n\\n" f"- LLM 今日调用: **{h['today_total_calls']}** 次\\n" \
               f"- 平均响应: **{h['avg_duration_sec']}s**\\n" f"- 最长响应: **{h['max_duration_sec']}s**\\n" \
               f"- 错误率: **{h['error_rate']}**\\n" f"- 今日内容生成: **{h['today_generations']}** 节\\n" \
               f"- 近期记录: **{h['recent_calls']}** 条"
    except Exception as e:
        logger.exception("健康检查失败")
        return f"*健康检查不可用: {e}*"


def _load_memories(session: Session, category_filter: str = "all") -> str:
    """加载记忆数据并渲染为 Markdown 字符串。"""
    try:
        from ktem.db.engine import engine
        provider = SQLiteMemoryProvider(engine)
        items = provider.get("default", limit=100)
        groups = {}
        for item in items:
            if category_filter != "all" and item.category != category_filter:
                continue
            groups.setdefault(item.category, []).append(item)
        icons = {"profile": "👤", "error_pattern": "⚠️", "preference": "⭐", "conversation_state": "💬"}
        lines = []
        for cat, mems in sorted(groups.items()):
            icon = icons.get(cat, "📌")
            expiry = CATEGORY_EXPIRY.get(cat)
            ttl = "永不过期" if expiry is None else f"{expiry}天"
            lines.append(f"### {icon} **{cat}** ({len(mems)}条, TTL: {ttl})")
            for m in mems:
                conf = "🟢" if m.confidence > 0.8 else ("🟡" if m.confidence > 0.5 else "🔴")
                seen = f" ({m.seen_count}次)" if m.seen_count > 1 else ""
                lines.append(f"- {conf} {m.content}{seen}")
        md = "\\n\\n".join(lines) if lines else "*暂无记忆数据*"
        return md
    except Exception as e:
        logger.exception("加载记忆失败")
        return f"*加载失败: {e}*\n\n\ndef _export_anki(session: Session, project_id: int) -> bytes:\n    \"\"\"Anki 导出，返回 bytes 字符串。\"\"\"\n    try:\n        return export_anki_apkg(session, project_id)\n    except Exception as e:\n        logger.exception(\"导出 Anki 失败\")\n        raise\n\n\ndef _export_markdown(session: Session, project_id: int) -> str:\n    \"\"\"Markdown 导出，返回字符串。\"\"\"\n    try:\n        return export_markdown(session, project_id)\n    except Exception as e:\n        logger.exception(\"导出 Markdown 失败\")\n        raise\n\n\ndef _export_html(session: Session, project_id: int) -> str:\n    \"\"\"HTML 报告导出，返回字符串。\"\"\"\n    try:\n        return export_progress_report(session, project_id)\n    except Exception as e:\n        logger.exception(\"导出 HTML 失败\")\n        raise\n\n\ndef _parse_audit_project_ids(project_id: Any) -> List[int]:\n    \"\"\"解析项目 ID 列表（逗号/空格分隔），返回整数列表。\"\"\"\n    if project_id is None:\n        return []\n    raw = str(project_id).strip()\n    if not raw or raw in {\"0\", \"0.0\"}:\n        return []\n    for sep in [\",\", \"；\", \";\", \"\\n\", \"\\t\"]:\n        raw = raw.replace(sep, \" \")\n    ids = []\n    for part in raw.split():\n        try:\n            value = int(float(part))\n            if value > 0 and value not in ids:\n                ids.append(value)\n        except (ValueError, TypeError):\n            pass\n    return ids\n\n\ndef _handle_audit_project(project_id: Any) -> tuple[str, str]:\n    \"\"\"批量审计旧路线，返回 (result_string, status_message) 元组。\"\"\"\n    try:\n        project_ids = _parse_audit_project_ids(project_id)\n        from learning_ext.db.models import LearningProject\n        with Session(engine) as session:\n            if not project_ids:\n                project_ids = [p.id for p in session.exec(select(LearningProject).order_by(LearningProject.id)).all() if p.id is not None]\n            if not project_ids:\n                return \"*当前没有可审计的项目*\", \"\"\n            results = []\n            for pid in project_ids:\n                with Session(engine) as s:\n                    project = s.get(LearningProject, pid)\n                    if project is None:\n                        continue\n                    current = load_roadmap(s, pid)\n                    audit, improved = audit_existing_roadmap(roadmap=current, topic=project.topic,\n                                                            background=project.background, goal=project.goal,\n                                                            weekly_hours=project.weekly_hours)\n                    replace_project_roadmap(s, pid, improved)\n                regen = regenerate_all_content(project_id=pid, force=True)\n                results.append({\"project_id\": pid, \"topic\": project.topic, \"title\": project.title, \"audit\": audit, \"queued\": regen[\"queued\"]})\n            if not results:\n                return \"⚠️ 没有成功审计的项目\", \"\"\n            summary_lines = [\"## 🧭 批量审计结果\"]\n            for r in results:\n                audit = r[\"audit\"] or {}\n                summary_lines.append(f\"- 项目 #{{r['project_id']}} {{r['topic']}}：评分 {{audit.get('score', '未知')}}，结论 {{audit.get('verdict', '未知')}}，已排队 {{r['queued']}} 节\")\n            return \"\\n\".join(summary_lines), f\"✅ 已完成 {{len(results)}} 个项目审计\"\n    except Exception as e:\n        logger.exception(\"批量审计失败\")\n        return f\"❌ 审计失败: {e}\", \"\"\n\n\ndef _load_errors(session: Session, project_id: int | None) -> dict:\n    \"\"\"加载错题详情，返回包含 count_md、stats_md、error_md 的 dict。\"\"\"\n    try:\n        errors = get_error_attempts(session, user_id=\"default\", project_id=project_id, limit=100)\n        stats = get_error_stats(session, user_id=\"default\", project_id=project_id)\n        total = stats.get(\"total\", 0)\n        week = stats.get(\"week_count\", 0)\n        count_md = (f\"**累计错题**: {{total}} 题 | **近7天**: {{week}} 题\"\n                    if total > 0 else \"*暂无错题记录*\")\n        by_node = stats.get(\"by_node\", [])\n        if by_node:\n            stats_lines = [\"### 各知识点错题分布\"]\n            for item in sorted(by_node, key=lambda x: x[\"count\"], reverse=True)[:10]:\n                stats_lines.append(f\"- [{{item['code']}}] {{item['title']}}: **{{item['count']}}** 道错题\")\n            stats_md = \"\\n\".join(stats_lines)\n        else:\n            stats_md = \"*暂无统计数据*\"\n        if not errors:\n            error_md = \"\\n✅ **太棒了！暂无错题记录。**\"\n        else:\n            lines = []\n            for i, e in enumerate(errors[:20], 1):\n                qtype_icon = {\"choice\": \"🔘\", \"fill\": \"✏️\", \"short\": \"📝\", \"practice\": \"🧪\"}.get(e.get(\"qtype\", \"❓\"))\n                lines.append(f\"### {{i}}. {{qtype_icon}} {{e['question'][:100]}}\")\n                lines.append(f\"\\n- **你的答案**: {{e['your_answer']}}\")\n                lines.append(f\"- **正确答案**: {{e['correct_answer']}}\")\n                if e.get(\"node_code\"):\n                    lines.append(f\"- **知识点**: [{{e['node_code']}}] {{e['node_title']}}\")\n                if e.get(\"feedback\"):\n                    lines.append(f\"- **解析**: {{e['feedback'][:200]}}\")\n                lines.append(\"\")\n            error_md = f\"共 {{len(errors)}} 道错题（显示最近 20 道）\\n\\n\" + \"\\n\".join(lines)\n        return {\n            \"count_md\": count_md,\n            \"stats_md\": stats_md,\n            \"error_md\": error_md,\n        }\n    except Exception as e:\n        logger.exception(\"加载错题失败\")\n        return {\n            \"count_md\": f\"❌ 加载失败: {e}\",\n            \"stats_md\": \"\",\n            \"error_md\": \"\",\n        }\n\n# Re-export build_dashboard_data for reuse in dashboard service\nfrom learning_ext.dashboard.service import build_dashboard_data  # noqa: E402