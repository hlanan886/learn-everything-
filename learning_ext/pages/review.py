"""间隔复习 Tab — 基于 FSRS v6 的艾宾浩斯记忆曲线复习。

设计原则（参考 Anki/Quizlet）：
- 项目/卡组选择放在顶部显眼位置，而非折叠面板
- 无项目时无友好引导 + 一键生成卡片入口
- 卡片加载、评分、进度统计形成流畅闭环
- 工具功能（手动生成）作为辅助选项放在底部
"""

from __future__ import annotations

import logging

import gradio as gr
from ktem.app import BasePage
from ktem.db.engine import engine
from sqlmodel import Session, select

from learning_ext.fsrs_review import (
    RATING_AGAIN,
    RATING_EASY,
    RATING_GOOD,
    RATING_HARD,
    get_due_cards,
    get_review_stats,
    review_card,
)

logger = logging.getLogger(__name__)


class ReviewPage(BasePage):
    """FSRS 间隔重复复习页面"""

    def __init__(self, app):
        super().__init__(app)
        self.current_card_id = gr.State(None)
        self.current_project_id = gr.State(None)
        self._user_id = gr.State("default")
        self.shared_project = None

    def on_building_ui(self, shared_project=None):
        gr.Markdown(
            "# 🔄 间隔复习\n基于 FSRS v6 算法的艾宾浩斯记忆曲线复习。AI 从你学过的知识点提炼卡片，到期自动安排复习。"
        )
        self.shared_project = shared_project

        # ========== 顶部：统计概览（项目选择器由父 Tab 提供）==========
        if shared_project is None:
            with gr.Row():
                gr.Markdown("### 📚 选择学习项目")
                self.project_selector = gr.Dropdown(
                    label="学习项目", choices=[], value=None, interactive=True,
                    elem_id="le-review-project-id",
                )
                self.refresh_project_btn = gr.Button(
                    "🔄 刷新项目列表", size="sm", variant="secondary"
                )
        else:
            self.project_selector = shared_project
            # 隐藏刷新按钮（由共享区域统一管理）

        with gr.Row():
            with gr.Column(scale=2):
                gr.Markdown("### 📊 今日复习概况")
                self.stat_total = gr.Markdown("**总卡片数**：加载中...")
                self.stat_due = gr.Markdown("**今日待复习**：加载中...")
                self.stat_new = gr.Markdown("**新卡片**：加载中...")

        # ========== 无项目时的引导区域 ==========
        with gr.Row():
            self.empty_state = gr.HTML("")

        gr.Markdown("---\n### 🎴 当前卡片")
        self.card_front = gr.Markdown("*请先选择上方项目，然后点击「加载下一张」开始复习*")
        with gr.Accordion("📌 展开看答案", open=False):
            self.card_back = gr.Markdown("")

        with gr.Row(equal_height=True):
            self.btn_load = gr.Button("📥 加载下一张", variant="primary", interactive=False)
        with gr.Row(equal_height=True):
            self.btn_again = gr.Button("😖 重来", variant="stop", interactive=False)
            self.btn_hard = gr.Button("😰 困难", interactive=False)
            self.btn_good = gr.Button("🙂 良好", variant="primary", interactive=False)
            self.btn_easy = gr.Button("😄 简单", interactive=False)

        self.status = gr.Markdown("")

        # ========== 工具区：手动生成卡片（从折叠面板改为平铺辅助区）==========
        with gr.Accordion("🛠️ 高级工具", open=False):
            gr.Markdown("*当 AI 自动生成的卡片不够时，可手动为知识点重新生成*")
            with gr.Row():
                self.gen_card_project = gr.Dropdown(
                    label="选择项目", choices=[], value=None, interactive=True
                )
                self.gen_card_btn = gr.Button(
                    "🃏 生成复习卡片", variant="secondary"
                )
            self.gen_card_status = gr.Markdown("*点击按钮为所选项目的知识点生成复习卡片*")

    def on_register_events(self):
        # 项目选择器事件
        outputs_main = [
            self.stat_total, self.stat_due, self.stat_new,
            self.empty_state,
            self.card_front, self.card_back, self.current_card_id,
            self.current_project_id,
            self.btn_load, self.btn_again, self.btn_good, self.btn_easy,
            self.status,
        ]

        self.project_selector.change(
            fn=self._on_project_select,
            inputs=[self.project_selector, self._user_id],
            outputs=outputs_main,
        )
        # 复习页项目选择 → 持久化到共享项目选择器
        self.project_selector.change(
            fn=None,
            inputs=[],
            outputs=[],
            js="""(val)=>{try{var s;try{s=JSON.parse(localStorage.getItem('le_state'))||{}}catch(e){s={}};s.review_quiz=s.review_quiz||{};s.review_quiz.project_id=val||null;s.review=s.review||{};s.review.project_id=val||null;localStorage.setItem('le_state',JSON.stringify(s))}catch(e){}}""",
        )
        # Note: State has no .change() in Gradio 4.31
        if not self.shared_project:
            self.refresh_project_btn.click(
                fn=self._load_projects_and_apply,
                outputs=outputs_main,
            ).then(
                fn=self._refresh_stats,
                inputs=[self.current_project_id, self._user_id],
                outputs=[self.stat_total, self.stat_due, self.stat_new],
            )

        # 卡片操作事件
        self.btn_load.click(
            fn=self._load_next,
            inputs=[self.current_project_id, self._user_id],
            outputs=[self.card_front, self.card_back, self.current_card_id, self.status],
        ).then(
            fn=self._refresh_stats,
            inputs=[self.current_project_id, self._user_id],
            outputs=[self.stat_total, self.stat_due, self.stat_new],
        )
        self.btn_again.click(
            fn=lambda cid, uid="default": self._review(cid, RATING_AGAIN, uid),
            inputs=[self.current_card_id, self._user_id],
            outputs=[self.status],
        ).then(
            fn=self._load_next,
            inputs=[self.current_project_id, self._user_id],
            outputs=[self.card_front, self.card_back, self.current_card_id, self.status],
        )
        self.btn_hard.click(
            fn=lambda cid, uid="default": self._review(cid, RATING_HARD, uid),
            inputs=[self.current_card_id, self._user_id],
            outputs=[self.status],
        ).then(
            fn=self._load_next,
            inputs=[self.current_project_id, self._user_id],
            outputs=[self.card_front, self.card_back, self.current_card_id, self.status],
        )
        self.btn_good.click(
            fn=lambda cid, uid="default": self._review(cid, RATING_GOOD, uid),
            inputs=[self.current_card_id, self._user_id],
            outputs=[self.status],
        ).then(
            fn=self._load_next,
            inputs=[self.current_project_id, self._user_id],
            outputs=[self.card_front, self.card_back, self.current_card_id, self.status],
        )
        self.btn_easy.click(
            fn=lambda cid, uid="default": self._review(cid, RATING_EASY, uid),
            inputs=[self.current_card_id, self._user_id],
            outputs=[self.status],
        ).then(
            fn=self._load_next,
            inputs=[self.current_project_id, self._user_id],
            outputs=[self.card_front, self.card_back, self.current_card_id, self.status],
        ).then(
            fn=self._refresh_stats,
            inputs=[self.current_project_id, self._user_id],
            outputs=[self.stat_total, self.stat_due, self.stat_new],
        )

        # 工具区：加载项目列表用于手动生成卡片（延迟到用户展开折叠面板时）
        # 移除 demo.load() 预加载，避免与 _load_projects_and_apply 重复查询
        self.gen_card_btn.click(
            fn=self._generate_all_cards,
            inputs=[self.gen_card_project, self._user_id],
            outputs=[self.gen_card_status, self.stat_total, self.stat_due],
        )

        # 页面加载时初始化（仅在非共享模式下）
        if not self.shared_project:
            try:
                self.app.app.load(fn=self._load_projects_and_apply, outputs=outputs_main)
            except Exception as e:
                logger.warning(f"复习 Tab 初始化事件注册失败: {e}")

    def _load_projects_and_apply(self):
        """加载项目列表并返回初始状态。"""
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
        except Exception:
            choices = []

        if not choices:
            return (
                gr.update(value="**总卡片数**：0"),
                gr.update(value="**今日待复习**：0"),
                gr.update(value="**新卡片**：0"),
                self._render_empty_state(),
                "*请先创建学习项目*", "", None,
                gr.update(),  # current_project_id
                gr.update(interactive=False), gr.update(interactive=False),
                gr.update(interactive=False), gr.update(interactive=False),
                "⚠️ 暂无学习项目，请先通过「学习路径」创建一个项目",
            )

        return (
            gr.update(choices=choices, value=choices[0][1]),
            gr.update(value="**总卡片数**：加载中..."),
            gr.update(value="**今日待复习**：加载中..."),
            gr.update(value="**新卡片**：加载中..."),
            gr.update(), gr.update(), None, int(choices[0][1]),
            gr.update(interactive=False), gr.update(interactive=False),
            gr.update(interactive=False), gr.update(interactive=False),
            f"✅ 已选择项目 {choices[0][1]}，点击下方「加载下一张」开始复习",
        )

    def _on_project_select(self, project_id, user_id):
        """切换项目时更新所有状态。"""
        from learning_ext.fsrs_review.service import get_review_stats

        pid = self._parse_project_id(project_id)
        if pid is None:
            return (
                gr.update(value="**总卡片数**：0"),
                gr.update(value="**今日待复习**：0"),
                gr.update(value="**新卡片**：0"),
                self._render_empty_state(),
                "*请先选择一个项目*", "", None,
                gr.update(),  # current_project_id
                gr.update(interactive=False), gr.update(interactive=False),
                gr.update(interactive=False), gr.update(interactive=False),
                "⚠️ 未选择项目",
            )

        try:
            with Session(engine) as session:
                stats = get_review_stats(session, user_id=user_id, project_id=pid)
                total_md = f"**总卡片数**：{stats['total_cards']}"
                due_md = f"**今日待复习**：{stats['due_count']}"
                new_md = f"**新卡片**：{stats.get('new_cards', 0)}"

                btn_interactive = True

                return (
                    gr.update(value=total_md),
                    gr.update(value=due_md),
                    gr.update(value=new_md),
                    gr.update(),
                    f"### 项目 #{pid} 的卡片\n点击下方「加载下一张」开始复习",
                    "", pid,
                    gr.update(interactive=btn_interactive),
                    gr.update(interactive=False),
                    gr.update(interactive=btn_interactive),
                    gr.update(interactive=btn_interactive),
                    f"✅ 已加载项目 #{pid} — {stats['total_cards']} 张卡片，{stats['due_count']} 张待复习",
                )
        except Exception as e:
            logger.exception("加载项目数据失败")
            return (
                gr.update(value="**总卡片数**：0"),
                gr.update(value="**今日待复习**：0"),
                gr.update(value="**新卡片**：0"),
                gr.update(),
                f"*加载失败: {e}*", "", None,
                gr.update(),  # current_project_id
                gr.update(interactive=False), gr.update(interactive=False),
                gr.update(interactive=False), gr.update(interactive=False),
                f"❌ 加载数据失败: {e}",
            )

    @staticmethod
    def _render_empty_state():
        """无项目时的友好引导界面（参考 Anki 的空状态设计）。"""
        return f"""
<div style="text-align:center;padding:32px 16px;background:linear-gradient(135deg,#F8FAFC,#EEF2FF);border-radius:12px;margin:16px 0;">
  <div style="font-size:48px;margin-bottom:12px;">📭</div>
  <div style="font-size:18px;font-weight:600;color:#1E293B;margin-bottom:8px;">
    还没有学习项目
  </div>
  <div style="color:#64748B;margin-bottom:20px;line-height:1.6;">
    间隔复习需要先从「学习路径」页面创建项目并生成知识点。<br>
    系统会自动从知识点中提炼复习卡片。
  </div>
  <details style="text-align:left;max-width:500px;margin:0 auto;background:white;border-radius:8px;padding:16px;box-shadow:0 1px 3px rgba(0,0,0,0.1);">
    <summary style="cursor:pointer;font-weight:600;color:#4F46E5;">👉 如何开始？</summary>
    <ol style="margin:12px 0 0 20px;color:#334155;line-height:1.8;">
      <li>切换到 <b>「学习路线」</b> 标签页</li>
      <li>输入你的学习目标，让 AI 生成学习路线</li>
      <li>回到本页面，选择刚创建的项目</li>
      <li>点击 <b>「🃏 生成复习卡片」</b>（展开底部工具区）</li>
      <li>开始复习！</li>
    </ol>
  </details>
</div>
"""

    @staticmethod
    def _parse_project_id(project_id):
        if project_id in (None, "", 0):
            return None
        try:
            return int(project_id)
        except (TypeError, ValueError):
            return None

    def _load_next(self, project_id, user_id):
        try:
            pid = self._parse_project_id(project_id) if project_id else None
            with Session(engine) as session:
                cards = get_due_cards(session, user_id=user_id, project_id=pid, limit=1)
                if not cards:
                    return (
                        "*🎉 太棒了！当前没有到期卡片，今天复习任务完成啦！*",
                        "",
                        None,
                        "✅ 今日复习完成",
                    )
                c = cards[0]
                return f"### {c.front}", c.back, c.id, ""
        except Exception as e:
            logger.exception("加载卡片失败")
            return "*加载失败*", "", None, f"❌ {e}"

    @staticmethod
    def _refresh_stats(project_id=None, user_id="default"):
        """刷新复习统计。"""
        try:
            with Session(engine) as session:
                stats = get_review_stats(session, user_id=user_id, project_id=project_id)
                total_md = f"**总卡片数**：{stats['total_cards']}"
                due_md = f"**今日待复习**：{stats['due_count']}"
                new_md = f"**新卡片**：{stats.get('new_cards', 0)}"
                return (
                    gr.update(value=total_md),
                    gr.update(value=due_md),
                    gr.update(value=new_md),
                )
        except Exception:
            return gr.update(), gr.update(), gr.update()

    def _review(self, card_id, rating, user_id="default"):
        if not card_id:
            return "⚠️ 请先点击「加载下一张」"
        try:
            with Session(engine) as session:
                review_card(session, int(card_id), rating, user_id)
                return "✅ 已记录评分，继续下一张..."
        except Exception as e:
            logger.exception("复习失败")
            return f"❌ {e}"

    def _generate_all_cards(self, project_id, user_id="default"):
        """为指定项目的所有知识点批量生成复习卡片。"""
        if not project_id:
            return "*请先选择一个项目*", gr.update(), gr.update()
        try:
            pid = int(project_id)
            from learning_ext.db.models import KnowledgeNode
            from learning_ext.fsrs_review.service import generate_cards_from_node

            with Session(engine) as session:
                nodes = list(
                    session.exec(
                        select(KnowledgeNode)
                        .where(KnowledgeNode.project_id == pid)
                    ).all()
                )
                if not nodes:
                    return (
                        f"⚠️ 项目 #{pid} 暂无知识点，请先在「学习路线」页面生成学习路径。",
                        gr.update(), gr.update(),
                    )

                generated = 0
                failed = 0
                details = []
                for node in nodes:
                    content = node.description or ""
                    if not content.strip():
                        details.append(f"⏭ [{node.code}] {node.title}（无内容）")
                        continue
                    try:
                        cards = generate_cards_from_node(
                            session, node.id, user_id=user_id,
                            content=content, count=3,
                        )
                        if cards:
                            generated += len(cards)
                            details.append(f"✅ [{node.code}] {node.title} → {len(cards)} 张卡片")
                        else:
                            failed += 1
                            details.append(f"⚠️ [{node.code}] {node.title}（AI 未生成）")
                    except Exception as e:
                        failed += 1
                        details.append(f"❌ [{node.code}] {node.title}: {e}")

                # 刷新统计
                stats = get_review_stats(session, user_id=user_id, project_id=pid)
                total_md = f"**总卡片数**：{stats['total_cards']}"
                due_md = f"**今日待复习**：{stats['due_count']}"

                md = "\n".join(details[:20])
                if len(details) > 20:
                    md += f"\n\n*... 共处理 {len(nodes)} 个节点*"
                md += f"\n\n---\n✅ 成功生成 **{generated}** 张卡片，跳过/失败 **{failed}** 个节点"
                return md, gr.update(value=total_md), gr.update(value=due_md)
        except Exception as e:
            logger.exception("批量生成卡片失败")
            return f"❌ 生成失败: {e}", gr.update(), gr.update()
