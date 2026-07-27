from __future__ import annotations

import logging

import gradio as gr
import plotly.graph_objects as go
from ktem.app import BasePage
from ktem.db.engine import engine
from sqlmodel import Session, select

from learning_ext.dashboard import build_dashboard_data, seed_demo_learning_data

logger = logging.getLogger(__name__)


class DashboardPage(BasePage):
    """学习进度看板"""

    def __init__(self, app):
        super().__init__(app)

    def on_building_ui(self):
        gr.Markdown("# 📊 学习看板")
        with gr.Row():
            self.project_id = gr.Dropdown(
                label="项目",
                choices=[],
                value=None,
                interactive=True,
                scale=3,
                elem_id="le-dashboard-project-id",
            )
            self.refresh_btn = gr.Button("🔄 刷新", size="sm", scale=1)
            self.seed_btn = gr.Button("🧪 生成测试数据", size="sm", scale=1)
            self.generate_report_btn = gr.Button("🤖 生成今日日报", size="sm", scale=1)

        self.metric_html = gr.HTML("")

        with gr.Row():
            with gr.Column(scale=2):
                gr.Markdown("### 📌 状态分布")
                self.status_md = gr.Markdown("")
            with gr.Column(scale=3):
                gr.Markdown("### 📅 最近 14 天学习热力")
                self.heatmap = gr.Plot(label="学习分钟")

        # ---- 甘特图 ----
        gr.Markdown("### 📊 知识点进度甘特图")
        self.gantt_plot = gr.Plot(label="知识节点进度")

        gr.Markdown("### 📝 最新学习日报")
        self.report = gr.Markdown("")
        self.status = gr.Markdown("")

        # ---- 记忆管理 ----
        with gr.Accordion("🧠 我的学习画像", open=False):
            self.mem_refresh_btn = gr.Button("🔄 刷新记忆", size="sm")
            self.mem_category_filter = gr.Dropdown(
                choices=["all", "profile", "error_pattern", "preference", "conversation_state"],
                value="all",
                label="分类筛选",
                elem_id="le-dashboard-mem-category",
            )
            self.mem_md = gr.Markdown("*点击「刷新记忆」查看*")
            self.mem_status = gr.Markdown("")

        # ---- 内容质量趋势 ----
        with gr.Accordion("📈 内容质量趋势", open=False):
            self.quality_trend_plot = gr.Plot(label="审计评分趋势")
            self.quality_refresh_btn = gr.Button("🔄 刷新趋势", size="sm")

        # ---- 错题详情 ----
        with gr.Accordion("📋 错题详情", open=False):
            with gr.Row():
                self.errorbook_project_id = gr.Dropdown(
                    label="学习项目", choices=[], value=None, interactive=True, scale=3,
                )
                self.refresh_errorbook_btn = gr.Button(
                    "🔄 刷新", size="sm", scale=1
                )
            self.error_count_md = gr.Markdown("*暂无错题记录*")
            with gr.Accordion("📊 错题统计", open=False):
                self.error_stats_md = gr.Markdown("")
            gr.Markdown("---\n### 📝 错题列表")
            self.error_list_md = gr.Markdown("*点击「刷新」查看*")

        # ---- 批量审计 ----
        with gr.Accordion("🔧 批量审计", open=False):
            gr.Markdown(
                "对已有项目执行路线完整性审计并批量重生成课程内容。"
                "可输入单个 ID、多个 ID（逗号/空格分隔），或留空审计全部项目。"
            )
            with gr.Row():
                self.audit_project_id = gr.Textbox(
                    label="项目 ID（留空=全部）",
                    placeholder="例如：3 或 3,5,8",
                    lines=1,
                )
                self.audit_project_btn = gr.Button(
                    "🧭 审计并重生成该项目", variant="primary"
                )
            self.audit_project_output = gr.Markdown("")

        # ---- 系统健康 ----
        with gr.Accordion("🔧 系统健康", open=False):
            self.health_md = gr.Markdown("")
            self.health_btn = gr.Button("🔄 检查健康", size="sm")
            self.health_btn.click(
                fn=self._load_health, outputs=[self.health_md],
            )
        with gr.Accordion("📤 导出数据", open=False):
            gr.Markdown("*选择导出格式，生成后可下载或复制*")
            with gr.Row():
                self.export_anki_btn = gr.Button("🃏 Anki 牌组", size="sm")
                self.export_md_btn = gr.Button("📝 Markdown", size="sm")
                self.export_html_btn = gr.Button("📊 HTML 报告", size="sm")
            self.export_output = gr.Textbox(
                label="导出内容", lines=8, interactive=False
            )
            self.export_status = gr.Markdown("")

        # ---- 清除持久化状态 ----
        with gr.Row():
            gr.Markdown("")
            self.clear_state_btn = gr.Button("🗑 清除所有本地缓存状态", size="sm", variant="secondary")
        self.clear_status = gr.Markdown("")

    def on_register_events(self):
        outputs = [
            self.project_id,
            self.metric_html,
            self.status_md,
            self.heatmap,
            self.gantt_plot,
            self.report,
            self.status,
        ]
        self.project_id.change(
            fn=self._load_dashboard,
            inputs=[self.project_id],
            outputs=outputs,
        )
        # 看板项目选择 → 持久化到 localStorage
        self.project_id.change(
            fn=None,
            inputs=[],
            outputs=[],
            js="""(projectId)=>{try{var s;try{s=JSON.parse(localStorage.getItem('le_state'))||{}}catch(e){s={}};if(projectId!=null)s.dashboard=s.dashboard||{};if(s.dashboard)s.dashboard.project_id=projectId;localStorage.setItem('le_state',JSON.stringify(s))}catch(e){}}""",
        )
        # 记忆分类筛选 → 持久化
        self.mem_category_filter.change(
            fn=None,
            inputs=[],
            outputs=[],
            js="""(val)=>{try{var s;try{s=JSON.parse(localStorage.getItem('le_state'))||{}}catch(e){s={}};s.dashboard=s.dashboard||{};s.dashboard.memCategory=val||'all';localStorage.setItem('le_state',JSON.stringify(s))}catch(e){}}""",
        )
        self.refresh_btn.click(
            fn=self._load_dashboard,
            inputs=[self.project_id],
            outputs=outputs,
        )
        self.seed_btn.click(
            fn=self._seed_demo_data,
            inputs=[],
            outputs=outputs,
        )
        # 日报生成事件
        self.generate_report_btn.click(
            fn=self._generate_daily_report,
            inputs=[self.project_id],
            outputs=[self.report, self.status],
        )
        # 质量趋势刷新
        try:
            self.quality_refresh_btn.click(
                fn=self._load_quality_trend,
                inputs=[self.project_id],
                outputs=[self.quality_trend_plot],
            )
        except Exception as e:
            logger.warning(f"质量趋势按钮注册失败: {e}")
        # 记忆管理事件
        self.mem_refresh_btn.click(
            fn=self._load_memories,
            inputs=[self.mem_category_filter],
            outputs=[self.mem_md, self.mem_status],
        )
        # 导出事件
        self.export_anki_btn.click(
            fn=self._export_anki,
            inputs=[self.project_id],
            outputs=[self.export_output, self.export_status],
        )
        self.export_md_btn.click(
            fn=self._export_markdown,
            inputs=[self.project_id],
            outputs=[self.export_output, self.export_status],
        )
        self.export_html_btn.click(
            fn=self._export_html,
            inputs=[self.project_id],
            outputs=[self.export_output, self.export_status],
        )
        try:
            self._app.app.load(fn=self._load_dashboard, inputs=[], outputs=outputs)
        except Exception as e:
            logger.warning(f"看板初始化事件注册失败: {e}")

        # 清除本地缓存状态
        self.clear_state_btn.click(
            fn=None,
            inputs=[],
            outputs=[self.clear_status],
            js="""()=>{try{localStorage.removeItem('le_state');return '✅ 已清除所有本地缓存状态，刷新页面后生效'}catch(e){return '❌ 清除失败'}}""",
        )

        # ---- 错题详情事件 ----
        errorbook_outputs = [
            self.error_count_md, self.error_stats_md, self.error_list_md,
        ]
        self.refresh_errorbook_btn.click(
            fn=self._load_errors,
            inputs=[self.errorbook_project_id],
            outputs=errorbook_outputs,
        )

        # 看板项目选择 → 持久化到 localStorage（错题本项目）
        self.errorbook_project_id.change(
            fn=None,
            inputs=[],
            outputs=[],
            js="""(val)=>{try{var s;try{s=JSON.parse(localStorage.getItem('le_state'))||{}}catch(e){s={}};s.errorbook=s.errorbook||{};s.errorbook.project_id=val||null;localStorage.setItem('le_state',JSON.stringify(s))}catch(e){}}""",
        )

        # ---- 批量审计事件 ----
        self.audit_project_btn.click(
            fn=self._handle_audit_project,
            inputs=[self.audit_project_id],
            outputs=[self.audit_project_output, self.status],
        )

    def _seed_demo_data(self):
        with Session(engine) as session:
            project = seed_demo_learning_data(session)
            return self._dashboard_outputs(session, project.id, "✅ 测试数据已生成")

    def _load_dashboard(self, project_id=None):
        pid = self._parse_project_id(project_id)
        with Session(engine) as session:
            # 无项目时返回空状态，避免查询全量数据引发异常
            if pid is None:
                return self._empty_dashboard_outputs()
            return self._dashboard_outputs(session, pid, "")

    def _dashboard_outputs(self, session: Session, project_id: int | None, status: str):
        # 无项目：返回空状态 UI
        if project_id is None:
            return self._empty_dashboard_outputs()

        data = build_dashboard_data(session, project_id=project_id)
        value = str(data["project_id"]) if data["project_id"] is not None else None
        # 获取错题统计
        try:
            from learning_ext.errors.service import get_error_stats

            error_stats = get_error_stats(session, project_id=project_id)
            data["metrics"]["error_count"] = error_stats.get("total", 0)
        except Exception:
            data["metrics"]["error_count"] = 0

        # 复用 build_dashboard_data 已查到的 nodes/edges，避免重复查询
        gantt_fig = self._build_gantt_cached(session, project_id, data.get("_nodes"), data.get("_edges"))

        return (
            gr.update(choices=data["projects"], value=value),
            self._render_metrics(data["metrics"]),
            self._render_status(data["status_counts"]),
            self._build_heatmap(data["heatmap"]),
            gantt_fig,
            data["latest_report"],
            status,
        )

    @staticmethod
    def _empty_dashboard_outputs():
        """未选择项目时的空状态占位。"""
        empty_metrics = """
<div style="display:grid;grid-template-columns:repeat(3,minmax(140px,1fr));gap:12px;margin:24px 0;justify-content:center;">
  <div class="le-metric"><span class="val" style="color:#9CA3AF;">-</span><span class="lbl">知识点总数</span></div>
  <div class="le-metric"><span class="val" style="color:#9CA3AF;">-</span><span class="lbl">已掌握</span></div>
  <div class="le-metric"><span class="val" style="color:#9CA3AF;">-</span><span class="lbl">平均掌握度</span></div>
</div>
<p style="color:#6B7280;text-align:center;margin:32px 0;">
  请先选择一个项目，或点击 <b>「生成测试数据」</b> 快速创建演示项目。
</p>
"""
        fig_empty = go.Figure()
        fig_empty.add_annotation(
            text="请选择一个项目查看看板",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=15, color="#9CA3AF"),
        )
        fig_empty.update_layout(height=200, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        gantt_empty = go.Figure()
        gantt_empty.add_annotation(
            text="请先选择一个项目",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=15, color="#9CA3AF"),
        )
        gantt_empty.update_layout(height=160, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        return (
            gr.update(choices=[], value=None),
            gr.HTML(empty_metrics),
            gr.Markdown("*暂无数据*"),
            fig_empty,
            gantt_empty,
            "*请先选择一个项目*",
            "",
        )

    @staticmethod
    def _parse_project_id(project_id):
        if project_id in (None, "", 0):
            return None
        try:
            return int(project_id)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _render_metrics(metrics: dict) -> str:
        avg_mastery = metrics["avg_mastery"] * 100
        error_count = metrics.get("error_count", 0)
        return f"""
<div style="display:grid;grid-template-columns:repeat(6,minmax(110px,1fr));gap:12px;margin:12px 0;">
  <div class="le-metric"><span class="val">{metrics["total_nodes"]}</span><span class="lbl">知识点总数</span></div>
  <div class="le-metric"><span class="val">{metrics["mastered_nodes"]}</span><span class="lbl">已掌握</span></div>
  <div class="le-metric"><span class="val">{avg_mastery:.0f}%</span><span class="lbl">平均掌握度</span></div>
  <div class="le-metric"><span class="val">{metrics["week_minutes"]:.0f}</span><span class="lbl">近 7 天分钟</span></div>
  <div class="le-metric"><span class="val">{metrics["due_cards"]}/{metrics["total_cards"]}</span><span class="lbl">到期卡片</span></div>
  <div class="le-metric"><span class="val">{error_count}</span><span class="lbl">累计错题</span></div>
</div>
"""

    @staticmethod
    def _render_status(status_counts: dict) -> str:
        labels = {
            "mastered": "✅ 已掌握",
            "learning": "📖 学习中",
            "weak": "⚠️ 薄弱",
            "pending": "⏳ 待学",
            "skipped": "⏭ 跳过",
        }
        return "\n".join(
            f"- {labels[key]}：**{status_counts.get(key, 0)}**"
            for key in ["mastered", "learning", "weak", "pending", "skipped"]
        )

    @staticmethod
    def _build_heatmap(rows: list[dict]):
        fig = go.Figure(
            data=[
                go.Bar(
                    x=[row["date"] for row in rows],
                    y=[row["minutes"] for row in rows],
                    marker_color="#4F46E5",
                )
            ]
        )
        fig.update_layout(
            height=280,
            margin=dict(l=24, r=12, t=10, b=30),
            yaxis_title="分钟",
            xaxis_title="",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        return fig

    @staticmethod
    def _build_gantt_cached(session: Session, project_id: int | None,
                            cached_nodes=None, cached_edges=None) -> go.Figure:
        """构建甘特图，优先使用已查询的数据避免重复 DB 访问。"""
        from learning_ext.db.models import KnowledgeEdge, KnowledgeNode

        if project_id is None:
            fig = go.Figure()
            fig.add_annotation(
                text="请先选择一个项目",
                xref="paper", yref="paper",
                x=0.5, y=0.5, showarrow=False,
                font=dict(size=16, color="#999"),
            )
            return fig

        # 优先用缓存数据，没有才查 DB
        nodes = cached_nodes or list(session.exec(
            select(KnowledgeNode).where(KnowledgeNode.project_id == project_id)
        ).all())
        edges = cached_edges or list(session.exec(
            select(KnowledgeEdge).where(KnowledgeEdge.project_id == project_id)
        ).all())

        if not nodes:
            fig = go.Figure()
            fig.add_annotation(
                text="该项目暂无知识点",
                xref="paper", yref="paper",
                x=0.5, y=0.5, showarrow=False,
                font=dict(size=14, color="#999"),
            )
            return fig

        # 颜色映射
        status_colors = {
            "mastered": "#10B981",
            "learning": "#4F46E5",
            "reviewing": "#06B6D4",
            "weak": "#EF4444",
            "pending": "#D1D5DB",
            "skipped": "#9CA3AF",
        }

        # 构建条形数据：按阶段分组
        stages_order = ["base", "strengthen", "sprint"]
        stage_icons = {"base": "🌱", "strengthen": "💪", "sprint": "🔥"}
        y_labels = []
        label_to_idx = {}  # O(1) 查找替代 list.index() O(n)
        x_starts = []
        x_durations = []
        x_colors = []
        x_texts = []

        # 计算总估时用于时间轴
        total_hours = sum(n.est_hours for n in nodes)
        if total_hours == 0:
            total_hours = 1

        for node in sorted(nodes, key=lambda n: (n.code, n.stage)):
            stage_icon = stage_icons.get(node.stage, "")
            label = f"{stage_icon} [{node.code}] {node.title}"
            idx = len(y_labels)  # 当前索引即列表长度
            y_labels.append(label)
            label_to_idx[label] = idx  # 记录映射
            # 用 est_hours 占比作为条宽度
            duration = max(node.est_hours / total_hours * 100, 2)
            x_starts.append(0)
            x_durations.append(duration)
            x_colors.append(status_colors.get(node.status, "#D1D5DB"))
            x_texts.append(f"{node.title}\n{node.status} | 掌握度{node.mastery:.0%}")

        fig = go.Figure()
        # 主条形
        fig.add_trace(go.Bar(
            y=y_labels,
            x=x_durations,
            orientation='h',
            marker_color=x_colors,
            text=x_texts,
            hoverinfo='text',
            textposition='inside',
            insidetextanchor='middle',
            hoverlabel=dict(bgcolor="white", font_size=12),
        ))

        # 依赖箭头 (shape annotations)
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
                # 从 src 条形右端指向 tgt 条形左端
                shapes.append(dict(
                    type="line",
                    x0=100, y0=src_idx,
                    x1=0, y1=tgt_idx,
                    line=dict(color="#999", width=0.5, dash="dot"),
                    xref="x+paper", yref="y",
                ))
            except ValueError:
                pass

        fig.update_layout(
            height=max(len(nodes) * 28, 200),
            margin=dict(l=160, r=12, t=10, b=30),
            yaxis=dict(title="", autorange="reversed", showgrid=False, showticklabels=True),
            xaxis=dict(title="学习进度占比 (%)", showgrid=False),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            shapes=shapes,
            dragmode=False,
        )
        return fig

    def _generate_daily_report(self, project_id):
        """生成今日日报。"""
        pid = self._parse_project_id(project_id)
        if not pid:
            return "*请先选择一个项目*", "⚠️ 未选择项目"
        try:
            from learning_ext.daily_report.service import generate_daily_report

            with Session(engine) as s:
                report = generate_daily_report(s, project_id=int(pid))
            return report.content, f"✅ 日报已生成 ({report.report_date.strftime('%Y-%m-%d')})"
        except Exception as e:
            logger.exception("日报生成失败")
            return f"*生成失败: {e}*", f"❌ {e}"

    def _load_quality_trend(self, project_id):
        """加载内容质量趋势图。"""
        pid = self._parse_project_id(project_id)
        fig = go.Figure()
        if not pid:
            fig.add_annotation(
                text="请先选择一个项目",
                xref="paper", yref="paper",
                x=0.5, y=0.5, showarrow=False,
                font=dict(size=14, color="#999"),
            )
            return fig
        try:
            from learning_ext.audit.service import get_audit_history

            with Session(engine) as s:
                logs = get_audit_history(session=s, project_id=int(pid))
            if not logs:
                fig.add_annotation(
                    text="暂无审计记录，请在工作台对节点执行审计",
                    xref="paper", yref="paper",
                    x=0.5, y=0.5, showarrow=False,
                    font=dict(size=12, color="#999"),
                )
                return fig
            dates = [l.created_at.strftime("%m-%d %H:%M") for l in logs]
            scores = [l.score or 0 for l in logs]
            fig.add_trace(go.Scatter(
                x=dates, y=scores, mode="lines+markers",
                marker_color="#F59E0B", name="评分",
            ))
            fig.update_layout(
                height=250,
                margin=dict(l=40, r=12, t=10, b=40),
                xaxis_title="审计时间",
                yaxis_title="评分 (0-100)",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                yaxis=dict(range=[0, 110]),
            )
        except Exception:
            logger.exception("质量趋势加载失败")
        return fig

    def _load_health(self):
        """加载系统健康状态。"""
        try:
            from learning_ext.observability.metrics import MetricsCollector

            m = MetricsCollector()
            h = m.get_health_status()
            return (
                f"**📊 系统健康状态**\n\n"
                f"- LLM 今日调用: **{h['today_total_calls']}** 次\n"
                f"- 平均响应: **{h['avg_duration_sec']}s**\n"
                f"- 最长响应: **{h['max_duration_sec']}s**\n"
                f"- 错误率: **{h['error_rate']}**\n"
                f"- 今日内容生成: **{h['today_generations']}** 节\n"
                f"- 近期记录: **{h['recent_calls']}** 条"
            )
        except Exception as e:
            logger.exception("健康检查失败")
            return f"*健康检查不可用: {e}*"

    def _load_memories(self, category_filter):
        """加载记忆数据并渲染为 Markdown。"""
        try:
            from learning_ext.memory.provider import (
                CATEGORY_EXPIRY,
                MemoryProvider,
                SQLiteMemoryProvider,
            )

            provider = SQLiteMemoryProvider(engine)
            items = provider.get("default", limit=100)

            # 按 category 分组
            groups = {}
            for item in items:
                if category_filter != "all" and item.category != category_filter:
                    continue
                groups.setdefault(item.category, []).append(item)

            icons = {
                "profile": "👤",
                "error_pattern": "⚠️",
                "preference": "⭐",
                "conversation_state": "💬",
            }

            lines = []
            for cat, mems in sorted(groups.items()):
                icon = icons.get(cat, "📌")
                expiry = CATEGORY_EXPIRY.get(cat)
                ttl = "永不过期" if expiry is None else f"{expiry}天"
                lines.append(f"### {icon} **{cat}** ({len(mems)}条, TTL: {ttl})")
                for m in mems:
                    conf = "🟢" if m.confidence > 0.8 else ("🟡" if m.confidence > 0.5 else "🔴")
                    seen = f" (出现{m.seen_count}次)" if m.seen_count > 1 else ""
                    lines.append(f"- {conf} {m.content}{seen}")

            md = "\n\n".join(lines) if lines else "*暂无记忆数据*"
            return md, f"✅ 共 {len(items)} 条记忆"
        except Exception as e:
            logger.exception("加载记忆失败")
            return "*加载失败*", f"❌ {e}"

    def _export_anki(self, project_id):
        pid = self._parse_project_id(project_id)
        if not pid:
            return "", "⚠️ 请先选择项目"
        try:
            from learning_ext.exporter import export_anki_apkg

            with Session(engine) as s:
                data = export_anki_apkg(s, pid)
            preview = data[:3000].decode("utf-8", errors="replace")
            return preview, f"✅ Anki 牌组已生成（{len(data)} bytes）\n提示：保存为 .txt 后在 Anki 中导入。"
        except Exception as e:
            logger.exception("导出 Anki 失败")
            return "", f"❌ {e}"

    @staticmethod
    def _load_errors(project_id):
        """加载错题列表（复用 ErrorBookPage 逻辑）。"""
        try:
            from learning_ext.errors.service import get_error_attempts, get_error_stats

            pid = int(project_id) if project_id else None

            with Session(engine) as session:
                errors = get_error_attempts(session, user_id="default", project_id=pid, limit=100)
                stats = get_error_stats(session, user_id="default", project_id=pid)

            # 错误计数
            total = stats.get("total", 0)
            week = stats.get("week_count", 0)
            count_md = (
                f"**累计错题**: {total} 题 | **近7天**: {week} 题"
                if total > 0
                else "*暂无错题记录*"
            )

            # 统计信息
            by_node = stats.get("by_node", [])
            if by_node:
                stats_lines = ["### 各知识点错题分布"]
                for item in sorted(by_node, key=lambda x: x["count"], reverse=True)[:10]:
                    stats_lines.append(f"- [{item['code']}] {item['title']}: **{item['count']}** 道错题")
                stats_md = "\n".join(stats_lines)
            else:
                stats_md = "*暂无统计数据*"

            # 错题列表
            if not errors:
                error_md = "\n✅ **太棒了！暂无错题记录。**"
            else:
                lines = []
                for i, e in enumerate(errors[:20], 1):
                    qtype_icon = {"choice": "🔘", "fill": "✏️", "short": "📝", "practice": "🧪"}.get(e.get("qtype", ""), "❓")
                    lines.append(f"### {i}. {qtype_icon} {e['question'][:100]}")
                    lines.append(f"\n- **你的答案**: {e['your_answer']}")
                    lines.append(f"- **正确答案**: {e['correct_answer']}")
                    if e.get("node_code"):
                        lines.append(f"- **知识点**: [{e['node_code']}] {e['node_title']}")
                    if e.get("feedback"):
                        lines.append(f"- **解析**: {e['feedback'][:200]}")
                    lines.append("")
                error_md = f"共 {len(errors)} 道错题（显示最近 20 道）\n\n" + "\n".join(lines)

            return count_md, stats_md, error_md
        except Exception as e:
            logger.exception("加载错题失败")
            return f"❌ 加载失败: {e}", "", ""

    def _export_markdown(self, project_id):
        pid = self._parse_project_id(project_id)
        if not pid:
            return "", "⚠️ 请先选择项目"
        try:
            from learning_ext.exporter import export_markdown

            with Session(engine) as s:
                md = export_markdown(s, pid)
            return md, "✅ Markdown 笔记已生成，可复制保存。"
        except Exception as e:
            logger.exception("导出 Markdown 失败")
            return "", f"❌ {e}"

    def _export_html(self, project_id):
        pid = self._parse_project_id(project_id)
        if not pid:
            return "", "⚠️ 请先选择项目"
        try:
            from learning_ext.exporter import export_progress_report

            with Session(engine) as s:
                html = export_progress_report(s, pid)
            return html, "✅ HTML 报告已生成（浏览器打印可导出 PDF）。"
        except Exception as e:
            logger.exception("导出 HTML 失败")
            return "", f"❌ {e}"

    @staticmethod
    def _parse_audit_project_ids(project_id):
        """解析项目 ID 列表（复用 PathGeneratorPage 逻辑）。"""
        if project_id is None:
            return []
        raw = str(project_id).strip()
        if not raw or raw in {"0", "0.0"}:
            return []
        for sep in [",", "，", ";", "；", "\n", "\t"]:
            raw = raw.replace(sep, " ")
        ids = []
        for part in raw.split():
            try:
                value = int(float(part))
                if value > 0 and value not in ids:
                    ids.append(value)
            except (ValueError, TypeError):
                pass
        return ids

    def _handle_audit_project(self, project_id):
        """批量审计旧项目路线（复用 PathGeneratorPage 逻辑）。"""
        try:
            from learning_ext.path_generator import (
                audit_existing_roadmap,
                load_roadmap,
                replace_project_roadmap,
            )
            from learning_ext.progress.study import regenerate_all_content
            from learning_ext.db.models import LearningProject

            project_ids = self._parse_audit_project_ids(project_id)
            with Session(engine) as session:
                if not project_ids:
                    project_ids = [
                        p.id
                        for p in session.exec(
                            select(LearningProject).order_by(LearningProject.id)
                        ).all()
                        if p.id is not None
                    ]
                if not project_ids:
                    return "*当前没有可审计的项目*", ""

            results = []
            for pid in project_ids:
                with Session(engine) as session:
                    project = session.get(LearningProject, pid)
                    if project is None:
                        continue
                    current = load_roadmap(session, pid)
                    audit, improved = audit_existing_roadmap(
                        roadmap=current,
                        topic=project.topic,
                        background=project.background,
                        goal=project.goal,
                        weekly_hours=project.weekly_hours,
                    )
                    replace_project_roadmap(session, pid, improved)

                regen = regenerate_all_content(project_id=pid, force=True)
                results.append({
                    "project_id": pid,
                    "topic": project.topic,
                    "title": project.title,
                    "audit": audit,
                    "queued": regen["queued"],
                })

            if not results:
                return "⚠️ 没有成功审计的项目", ""

            summary_lines = ["## 🧭 批量审计结果"]
            for r in results:
                audit = r["audit"] or {}
                summary_lines.append(
                    f"- 项目 #{r['project_id']} {r['topic']}："
                    f"评分 {audit.get('score', '未知')}，"
                    f"结论 {audit.get('verdict', '未知')}，已排队 {r['queued']} 节"
                )

            return "\n".join(summary_lines), f"✅ 已完成 {len(results)} 个项目审计"
        except Exception as e:
            logger.exception("批量审计失败")
            return f"❌ 审计失败: {e}", ""
