"""错题本独立 Tab。

数据源: errors/service.py 的 get_error_attempts + group_errors_by_node
展示所有答错的题目，支持按知识点分组、按日期排序、重做错题。
"""

from __future__ import annotations

import logging

import gradio as gr
from ktem.app import BasePage
from ktem.db.engine import engine
from sqlmodel import Session, select

logger = logging.getLogger(__name__)


class ErrorBookPage(BasePage):
    """错题本页面"""

    def on_building_ui(self, shared_project=None):
        gr.Markdown(
            "# ❌ 错题本\n"
            "集中展示所有答错的题目，支持按知识点分组查看。\n"
            "> 💡 错题数据来自测验和日常练习，点击「刷新」获取最新记录。"
        )
        self.shared_project = shared_project

        if shared_project is None:
            with gr.Row():
                self.project_id = gr.Dropdown(
                    label="学习项目", choices=[], value=None, interactive=True, scale=3,
                    elem_id="le-errorbook-project-id",
                )
                self.refresh_proj_btn = gr.Button("🔄 刷新项目", scale=1)
                self.refresh_btn = gr.Button("📋 刷新错题", variant="primary", scale=1)
        else:
            self.project_id = shared_project
            # 刷新按钮放在共享区域
            with gr.Row():
                self.refresh_btn = gr.Button("📋 刷新错题", variant="primary")

        self.error_count_md = gr.Markdown("*暂无错题记录*")

        with gr.Accordion("📊 错题统计", open=False):
            self.error_stats_md = gr.Markdown("")

        gr.Markdown("---\n### 📝 错题列表")
        self.error_list_md = gr.Markdown("*点击「刷新错题」查看*")

        # 事件绑定
        self.refresh_btn.click(
            fn=self._load_errors,
            inputs=[self.project_id],
            outputs=[self.error_count_md, self.error_stats_md, self.error_list_md],
        )
        if not shared_project:
            self.refresh_proj_btn.click(
                fn=self._load_projects, outputs=[self.project_id]
            )
            try:
                self._app.app.load(fn=self._load_projects, outputs=[self.project_id])
            except Exception as e:
                logger.warning(f"错题本初始化事件注册失败: {e}")

        # 错题本项目选择 → 持久化到共享项目选择器
        self.project_id.change(
            fn=None,
            inputs=[],
            outputs=[],
            js="""(val)=>{try{var s;try{s=JSON.parse(localStorage.getItem('le_state'))||{}}catch(e){s={}};s.review_quiz=s.review_quiz||{};s.review_quiz.project_id=val||null;s.errorbook=s.errorbook||{};s.errorbook.project_id=val||null;localStorage.setItem('le_state',JSON.stringify(s))}catch(e){}}""",
        )

    # ---- 业务函数 ----

    def _load_projects(self):
        try:
            from learning_ext.db.models import LearningProject

            with Session(engine) as s:
                projs = list(
                    s.exec(
                        select(LearningProject)
                        .order_by(LearningProject.id.desc())
                        .limit(50)
                    ).all()
                )
                choices = [
                    (f"#{p.id} {p.title[:40]}", str(p.id)) for p in projs
                ]
                return gr.update(choices=choices, value=choices[0][1] if choices else None)
        except Exception:
            return gr.update(choices=[], value=None)

    def _load_errors(self, project_id):
        """加载错题列表。"""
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
