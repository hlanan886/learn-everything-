"""查漏补缺测验页面。

流程：
    1. 选择项目/节点范围 → AI 出题
    2. 逐题作答，即时批改反馈
    3. 完成后展示得分 + 薄弱点分析
"""

from __future__ import annotations

import json
import logging

import gradio as gr
from ktem.app import BasePage
from ktem.db.engine import engine
from sqlmodel import Session, select

from learning_ext.db.models import KnowledgeNode, QuizQuestion
from learning_ext.progress.study import get_next_learnable_nodes

logger = logging.getLogger(__name__)


class QuizPage(BasePage):
    """查漏补缺测验页面"""

    def __init__(self, app):
        super().__init__(app)
        self.current_quiz_id = gr.State(None)
        self.current_question_index = gr.State(0)
        self.quiz_questions = gr.State([])  # list[dict]
        self.quiz_answers = gr.State({})  # {question_id: user_answer}
        # 客户端计时：hidden Number 存储浏览器端题目显示时间戳（毫秒）
        self._client_timer_start = gr.Number(value=0, visible=False)

    def on_building_ui(self, shared_project=None):
        gr.Markdown(
            "# 📝 查漏补缺测验\n"
            "AI 根据你的**薄弱知识点**自动出题，支持选择/填空/简答/实操四种题型。\n"
            "答完后 AI 自动批改并更新掌握度。\n"
            "**💡 提示**：系统会记录每道题的答题用时和错误类型，帮你更精准地定位薄弱环节。"
        )
        self.shared_project = shared_project

        # ---- 配置区（项目选择器由父 Tab 提供） ----
        if shared_project is None:
            with gr.Row():
                with gr.Column(scale=2):
                    self.project_id = gr.Dropdown(
                        label="学习项目", choices=[], value=None, interactive=True,
                        elem_id="le-quiz-project-id",
                    )
                    self.refresh_proj_btn = gr.Button("🔄 刷新项目", size="sm")
        else:
            self.project_id = shared_project

        with gr.Row():
            with gr.Column(scale=1):
                self.count = gr.Slider(
                    label="题目数量", minimum=1, maximum=20, value=5, step=1,
                    elem_id="le-quiz-count",
                )
                self.qtype = gr.Dropdown(
                    label="题型",
                    choices=[
                        ("混合出题", "mixed"),
                        ("选择题", "choice"),
                        ("填空题", "fill"),
                        ("简答题", "short"),
                        ("实操题", "practice"),
                    ],
                    value="mixed",
                    elem_id="le-quiz-qtype",
                )
        self.btn_gen = gr.Button(
            "🎯 生成测验（优先针对薄弱点）", variant="primary"
        )

        # ---- 答题区 ----
        gr.Markdown("---\n### 📋 答题区")
        self.quiz_progress = gr.Markdown("*点击「生成测验」开始*")
        self.question_md = gr.Markdown("")  # 题干
        self.options_md = gr.Markdown("")  # 选项（选择题）

        with gr.Row():
            self.answer_input = gr.Textbox(
                label="你的答案",
                placeholder="输入答案...",
                lines=2,
            )
            self.choice_radio = gr.Radio(
                choices=[],
                label="",
                visible=False,
            )
        self.submit_btn = gr.Button("✅ 提交答案", variant="primary")

        # ---- 答题计时 + 错误类型 ----
        with gr.Row():
            self.timer_display = gr.Markdown("*⏱️ 开始答题*", visible=True)
            self.error_type_badge = gr.Markdown("", visible=False)
        # 客户端计时：hidden Number 存储浏览器端题目显示时间戳（毫秒）
        with gr.Column(visible=False):
            self._client_timer_start = gr.Number(value=0, visible=False)

        # ---- 批改结果 ----
        gr.Markdown("---\n### 📊 批改结果")
        self.result_md = gr.Markdown("")
        self.feedback_md = gr.Markdown("")

        # ---- 完成页 ----
        gr.Markdown("---\n### 🏁 测验完成")
        self.score_md = gr.Markdown("")
        with gr.Row():
            self.review_wrong_btn = gr.Button("❌ 错题回顾", variant="stop")
            self.analyze_btn = gr.Button("🧠 分析我的薄弱点", variant="secondary")
            self.retry_btn = gr.Button("🔄 再来一轮", variant="primary")

        self.status = gr.Markdown("")

        # ---- 事件绑定 ----
        self.analyze_btn.click(
            fn=self._analyze_weakness,
            outputs=[self.status],
        )
        self.review_wrong_btn.click(
            fn=self._review_wrong,
            inputs=[],
            outputs=[self.status],
        )
        self.retry_btn.click(
            fn=lambda: (
                gr.update(), "", "", "", "",
                gr.update(visible=False), None, 0, [], {},
                "", gr.update(), gr.update(), "",
                gr.update(value="*⏱️ 开始答题*", visible=True),
                gr.update(visible=False), 0,
            ),
            inputs=[],
            outputs=[
                self.project_id, self.quiz_progress, self.question_md,
                self.options_md, self.answer_input, self.choice_radio,
                self.current_quiz_id, self.current_question_index,
                self.quiz_questions, self.quiz_answers,
                self.result_md, self.feedback_md, self.score_md, self.status,
                self.timer_display, self.error_type_badge,
                self._client_timer_start,
            ],
        )

    def on_register_events(self):
        # 加载项目列表（仅在非共享模式下）
        if not hasattr(self, 'shared_project') or not self.shared_project:
            self.refresh_proj_btn.click(
                fn=self._load_projects, outputs=[self.project_id]
            )
            try:
                self._app.app.load(fn=self._load_projects, outputs=[self.project_id])
            except Exception as e:
                logger.warning(f"测验 Tab 初始化事件注册失败: {e}")

        # 测验页项目选择 → 持久化到共享项目选择器
        self.project_id.change(
            fn=None,
            inputs=[],
            outputs=[],
            js="""(val)=>{try{var s;try{s=JSON.parse(localStorage.getItem('le_state'))||{}}catch(e){s={}};s.review_quiz=s.review_quiz||{};s.review_quiz.project_id=val||null;s.quiz=s.quiz||{};s.quiz.project_id=val||null;localStorage.setItem('le_state',JSON.stringify(s))}catch(e){}}""",
        )
        # 测验页题目数量 → 持久化
        self.count.change(
            fn=None,
            inputs=[],
            outputs=[],
            js="""(val)=>{try{var s;try{s=JSON.parse(localStorage.getItem('le_state'))||{}}catch(e){s={}};s.quiz=s.quiz||{};s.quiz.count=val||5;localStorage.setItem('le_state',JSON.stringify(s))}catch(e){}}""",
        )
        # 测验页题型 → 持久化
        self.qtype.change(
            fn=None,
            inputs=[],
            outputs=[],
            js="""(val)=>{try{var s;try{s=JSON.parse(localStorage.getItem('le_state'))||{}}catch(e){s={}};s.quiz=s.quiz||{};s.quiz.qtype=val||'mixed';localStorage.setItem('le_state',JSON.stringify(s))}catch(e){}}""",
        )

        # 生成测验 — 用 JS 记录浏览器端开始时间
        self.btn_gen.click(
            fn=self._generate_quiz,
            inputs=[self.project_id, self.count, self.qtype],
            outputs=[
                self.quiz_progress,
                self.question_md,
                self.options_md,
                self.answer_input,
                self.choice_radio,
                self.submit_btn,
                self.current_quiz_id,
                self.current_question_index,
                self.quiz_questions,
                self.quiz_answers,
                self.timer_display,
                self.error_type_badge,
            ],
        ).then(
            js="""(val) => {
                const timestamp = Date.now();
                return [timestamp];
            }""",
            inputs=[],
            outputs=[self._client_timer_start],
        )

        # 提交答案 — 传入客户端时间戳，后端计算用时
        self.submit_btn.click(
            fn=self._submit_answer,
            inputs=[
                self.current_quiz_id,
                self.current_question_index,
                self.quiz_questions,
                self.quiz_answers,
                self.answer_input,
                self.choice_radio,
                self._client_timer_start,
            ],
            outputs=[
                self.result_md,
                self.feedback_md,
                self.quiz_progress,
                self.question_md,
                self.options_md,
                self.answer_input,
                self.choice_radio,
                self.submit_btn,
                self.current_question_index,
                self.quiz_answers,
                self.timer_display,
                self.error_type_badge,
            ],
        ).then(
            fn=self._check_complete,
            inputs=[
                self.current_question_index,
                self.quiz_questions,
                self.quiz_answers,
            ],
            outputs=[
                self.score_md,
                self.review_wrong_btn,
                self.analyze_btn,
                self.retry_btn,
                self.status,
            ],
        )

    # ---- 业务函数 ----

    def _load_projects(self):
        """加载项目下拉框。"""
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

    def _generate_quiz(
        self, project_id, count, qtype
    ):
        """生成测验。"""
        if not project_id:
            return (
                "⚠️ 请先选择一个项目",
                "", "", "", "",
                gr.update(visible=False),
                None, 0, [], {},
                "*⏱️ 开始答题*", gr.update(visible=False),
            )
        try:
            pid = int(project_id)
            from learning_ext.progress.service import get_root_cause_weak_nodes
            from learning_ext.quiz.service import generate_quiz

            with Session(engine) as s:
                # 使用根因推断的薄弱点识别 (boundary > direct > upstream)
                root_weak = get_root_cause_weak_nodes(s, pid, threshold=0.55, limit=count * 3)
                if root_weak:
                    node_ids = [r.node_id for r in root_weak[:count]]
                    weak_hint = ""
                else:
                    # 没有薄弱点就随机选题
                    nodes = s.exec(
                        select(KnowledgeNode)
                        .where(KnowledgeNode.project_id == pid)
                        .where(KnowledgeNode.status != "mastered")
                        .limit(count)
                    ).all()
                    node_ids = [n.id for n in nodes]
                    weak_hint = ""

                if not node_ids:
                    return (
                        "⚠️ 该项目暂无可出题的知识点",
                        "", "", "", "",
                        gr.update(visible=False),
                        None, 0, [], {},
                        "*⏱️ 开始答题*", gr.update(visible=False),
                    )

                quiz = generate_quiz(
                    s, "default", node_ids,
                    project_id=pid, count=int(count), qtype=qtype,
                )
                # 在 Session 关闭前取出 quiz_id，避免 DetachedInstanceError
                quiz_id = quiz.id

            # 加载题目（用新 Session 查 DB）
            with Session(engine) as s:
                questions = list(
                    s.exec(
                        select(QuizQuestion)
                        .where(QuizQuestion.quiz_id == quiz_id)
                        .order_by(QuizQuestion.id)
                    ).all()
                )

            q_list = []
            for q in questions:
                opts = json.loads(q.options) if q.options else []
                q_list.append({
                    "id": q.id,
                    "qtype": q.qtype,
                    "stem": q.stem,
                    "options": opts,
                    "explanation": q.explanation or "",
                })

            if not q_list:
                return (
                    "⚠️ 未生成到题目，请重试",
                    "", "", "", "",
                    gr.update(visible=False),
                    None, 0, [], {},
                    "*⏱️ 开始答题*", gr.update(visible=False),
                )

            # 针对性提示：显示本次考察的薄弱点分类
            if root_weak and not weak_hint:
                cause_labels = {
                    "boundary": "🎯 可突破薄弱点",
                    "direct": "📌 直接薄弱点",
                    "upstream": "⬆️ 需先补前置",
                }
                cause_parts = []
                seen = set()
                for r in root_weak[:count]:
                    label = cause_labels[r.cause]
                    if r.cause not in seen:
                        cause_parts.append(f"{label}: {r.title}")
                        seen.add(r.cause)
                if cause_parts:
                    weak_hint = "\n" + " | ".join(cause_parts[:3])
                else:
                    weak_titles = [r.title for r in root_weak[:min(3, len(root_weak))]]
                    weak_hint = f"\n🎯 本次将重点考察你的薄弱点：{', '.join(weak_titles)}"

            first = q_list[0]
            return (
                f"📝 共 {len(q_list)} 题，开始第 1 题{weak_hint}",
                f"**Q1.** {first['stem']}",
                self._render_options(first["options"]) if first["options"] else "",
                "" if first["qtype"] != "choice" else "",
                gr.update(choices=first["options"], visible=bool(first["options"])),
                gr.update(visible=bool(first["qtype"] == "choice")),
                quiz.id, 0, q_list, {},
                f"⏱️ **第 1 题** — 请答题", gr.update(visible=False),
            )
        except Exception as e:
            logger.exception("生成测验失败")
            return (
                f"❌ 生成失败: {e}",
                "", "", "", "",
                gr.update(visible=False),
                None, 0, [], {},
                "*⏱️ 开始答题*", gr.update(visible=False),
            )

    @staticmethod
    def _render_options(options: list[str]) -> str:
        if not options:
            return ""
        return "\n".join(f"**{o}**" for o in options)

    @staticmethod
    def _format_ms(ms: int) -> str:
        """格式化毫秒为可读时间。"""
        if ms <= 0:
            return "未记录"
        if ms < 60_000:
            return f"{ms / 1000:.0f}秒"
        minutes = ms // 60_000
        seconds = (ms % 60_000) // 1000
        return f"{minutes}分{seconds}秒"

    def _submit_answer(
        self, quiz_id, q_idx, questions, answers, answer_text, choice_val,
        client_timer_start_ms,
    ):
        """提交单题答案并批改。"""
        if not questions or q_idx >= len(questions):
            return (
                "", "", "", "", "", "",
                gr.update(visible=False), q_idx, answers,
                "*⏱️ 开始答题*", gr.update(visible=False),
            )

        q = questions[q_idx]
        user_answer = (answer_text or "").strip()
        if choice_val:
            user_answer = choice_val.strip()

        if not user_answer:
            return (
                "⚠️ 请输入答案", "",
                f"📝 共 {len(questions)} 题，当前第 {q_idx + 1}/{len(questions)}",
                f"**Q{q_idx + 1}.** {q['stem']}",
                self._render_options(q.get("options", [])) if q.get("options") else "",
                gr.update(visible=bool(q.get("options"))),
                gr.update(visible=True), q_idx, answers,
                "*⏱️ 未提交*", gr.update(visible=False),
            )

        try:
            from learning_ext.quiz.service import grade_answer
            import time as _time

            # 客户端计时：用浏览器端题目显示时间戳计算耗时
            elapsed_ms = None
            if client_timer_start_ms and client_timer_start_ms > 0:
                elapsed_ms = int((_time.time() * 1000) - client_timer_start_ms)
                elapsed_ms = max(0, elapsed_ms)

            with Session(engine) as s:
                attempt = grade_answer(
                    s, q["id"], user_answer, "default",
                    response_time_ms=elapsed_ms,
                )
                is_correct = bool(attempt.is_correct)
                feedback = attempt.feedback or ""
                etype = attempt.error_type or ""
                edetail = attempt.error_detail or ""

            emoji = "✅" if is_correct else "❌"
            result = f"{emoji} **{'正确' if is_correct else '错误'}**\n\n{feedback}"

            # 显示错误类型标签（仅答错时）
            error_type_map = {
                "concept_gap": ("🔴 概念盲区", "不理解核心概念"),
                "calculation_error": ("🟠 计算失误", "思路对但算错了"),
                "misread": ("🟡 审题错误", "看错/理解错题目要求"),
                "incomplete": ("🟢 回答不完整", "要点有遗漏"),
            }
            if not is_correct and etype in error_type_map:
                label, desc = error_type_map[etype]
                error_md = f"**{label}**\n{edetail or desc}"
            else:
                error_md = ""

            answers[q["id"]] = user_answer
            new_idx = q_idx + 1
            total = len(questions)

            if new_idx < total:
                next_q = questions[new_idx]
                progress = f"📝 共 {total} 题，当前第 {new_idx + 1}/{total}"
                question_md = f"**Q{new_idx + 1}.** {next_q['stem']}"
                options_md = (
                    self._render_options(next_q.get("options", []))
                    if next_q.get("options")
                    else ""
                )
                show_choice = bool(next_q.get("options"))
                submit_visible = True
            else:
                progress = f"📝 全部 {total} 题已完成！"
                question_md = ""
                options_md = ""
                show_choice = False
                submit_visible = False

            return (
                result,
                feedback,
                progress,
                question_md,
                options_md,
                "" if not show_choice else "",
                gr.update(visible=show_choice),
                gr.update(visible=submit_visible),
                new_idx,
                answers,
                f"⏱️ 用时 {self._format_ms(elapsed_ms) if elapsed_ms else '未记录'}",
                gr.update(value=error_md, visible=bool(error_md)),
            )
        except Exception as e:
            logger.exception("批改失败")
            return (
                f"❌ 批改失败: {e}", "",
                f"📝 共 {len(questions)} 题，当前第 {q_idx + 1}/{len(questions)}",
                f"**Q{q_idx + 1}.** {q['stem']}",
                self._render_options(q.get("options", [])) if q.get("options") else "",
                gr.update(visible=bool(q.get("options"))),
                gr.update(visible=True), q_idx, answers,
                f"⏱️ 用时 {self._format_ms(elapsed_ms) if elapsed_ms else '未记录'}（批改失败）",
                gr.update(visible=False),
            )

    @staticmethod
    def _check_complete(q_idx, questions, answers):
        """检查是否全部答完，展示完成页。"""
        if not questions:
            return "", gr.update(), gr.update(), ""
        total = len(questions)
        answered = len(answers)
        if answered < total:
            return "", gr.update(), gr.update(), ""

        # 计算得分和错题详情（含错误类型统计）
        correct = 0
        wrong_details = []
        error_type_counts = {}
        avg_time_ms = 0
        try:
            from learning_ext.db.models import QuizAttempt
            from sqlmodel import select as sa_select

            quiz_id = None
            try:
                with Session(engine) as s:
                    q = s.get(QuizQuestion, questions[0]["id"])
                    if q:
                        quiz_id = q.quiz_id
            except Exception:
                pass

            total_response_time = 0
            if quiz_id:
                with Session(engine) as s:
                    attempts = list(
                        s.exec(
                            sa_select(QuizAttempt)
                            .where(QuizAttempt.question_id.in_([q["id"] for q in questions]))
                        ).all()
                    )
                    for a in attempts:
                        is_correct = bool(a.is_correct)
                        if is_correct:
                            correct += 1
                        else:
                            # 收集错题：题目 + 用户答案 + 反馈 + 错误类型
                            q_obj = s.get(QuizQuestion, a.question_id)
                            detail = {
                                "stem": q_obj.stem if q_obj else "",
                                "user_answer": a.user_answer,
                                "feedback": a.feedback or "",
                            }
                            if a.error_type and a.error_type != "none":
                                detail["error_type"] = a.error_type
                                detail["error_detail"] = a.error_detail or ""
                                error_type_counts[a.error_type] = error_type_counts.get(a.error_type, 0) + 1
                            else:
                                detail["error_type"] = "unknown"
                            wrong_details.append(detail)
                        if a.response_time_ms:
                            total_response_time += a.response_time_ms
        except Exception:
            pass

        wrong_count = len(wrong_details)
        score = f"**{correct}/{total}** ({correct / total:.0%} 正确率)"
        md = f"## 🎉 测验完成！\n\n得分：{score}"

        # 平均用时
        if total > 0 and total_response_time > 0:
            avg_time_ms = total_response_time // total
            md += f"\n\n⏱️ **平均用时**：{QuizPage._format_ms(avg_time_ms)}/题"

        # 错误类型分布
        if error_type_counts:
            type_labels = {
                "concept_gap": "🔴 概念盲区",
                "calculation_error": "🟠 计算失误",
                "misread": "🟡 审题错误",
                "incomplete": "🟢 回答不完整",
            }
            type_lines = []
            for etype, count in sorted(error_type_counts.items(), key=lambda x: -x[1]):
                label = type_labels.get(etype, etype)
                type_lines.append(f"{label} ×{count}")
            md += "\n\n📊 **错题分布**：" + " | ".join(type_lines)

        if wrong_count > 0:
            md += f"\n\n❌ **错题 {wrong_count} 题** — 点击「错题回顾」查看详情"
        else:
            md += "\n\n🏆 **全对！太棒了！**"
        return md, gr.update(visible=True), gr.update(visible=True), wrong_details

    def _analyze_weakness(self):
        """分析薄弱点并触发记忆提取。"""
        try:
            from learning_ext.memory.extractor import extract_from_quiz_completion
            from learning_ext.memory.service import MemoryService
            from learning_ext.memory.provider import SQLiteMemoryProvider
            from learning_ext.db.models import QuizAttempt, QuizQuestion
            from sqlmodel import select as sa_select

            # 构造 quiz_results 用于提取
            results = []
            error_type_counts = {}
            with Session(engine) as s:
                attempts = list(
                    s.exec(
                        sa_select(QuizAttempt)
                        .order_by(QuizAttempt.id.desc())
                        .limit(20)
                    ).all()
                )
                for a in attempts:
                    q = s.get(QuizQuestion, a.question_id)
                    if q:
                        results.append({
                            "question": q.stem[:80],
                            "correct": bool(a.is_correct),
                            "feedback": a.feedback or "",
                        })
                        if not bool(a.is_correct) and a.error_type and a.error_type != "none":
                            error_type_counts[a.error_type] = error_type_counts.get(a.error_type, 0) + 1

            svc = MemoryService(SQLiteMemoryProvider(engine))
            count = extract_from_quiz_completion(svc, "default", results)

            # 生成错误类型诊断
            diagnosis_parts = [f"✅ 已提取 {count} 条学习记忆"]
            if error_type_counts:
                type_labels = {
                    "concept_gap": "概念盲区（不理解核心原理）",
                    "calculation_error": "计算失误（思路对但算错）",
                    "misread": "审题错误（看错题/理解错要求）",
                    "incomplete": "回答不完整（要点有遗漏）",
                }
                sorted_types = sorted(error_type_counts.items(), key=lambda x: -x[1])
                top = sorted_types[0]
                label = type_labels.get(top[0], top[0])
                diagnosis_parts.append(f"\n📊 近 20 题错题分布：")
                for etype, cnt in sorted_types:
                    diagnosis_parts.append(f"  - {type_labels.get(etype, etype)} ×{cnt}")
                if top[0] == "concept_gap":
                    diagnosis_parts.append("\n💡 建议：概念盲区需要回到知识点重新学习，不要盲目刷题。")
                elif top[0] == "calculation_error":
                    diagnosis_parts.append("\n💡 建议：计算失误说明思路是对的，多做练习巩固即可。")
                elif top[0] == "misread":
                    diagnosis_parts.append("\n💡 建议：审题错误建议在答题前先圈出关键词。")
                else:
                    diagnosis_parts.append("\n💡 建议：回答不完整需要完善知识点的完整表述。")

            return "\n".join(diagnosis_parts)
        except Exception as e:
            logger.exception("分析薄弱点失败")
            return f"⚠️ 分析失败: {e}"

    def _review_wrong(self):
        """展示错题详情。"""
        try:
            from learning_ext.db.models import QuizAttempt, QuizQuestion
            from sqlmodel import select as sa_select

            with Session(engine) as s:
                wrong_attempts = list(
                    s.exec(
                        sa_select(QuizAttempt)
                        .join(QuizQuestion)
                        .where(QuizAttempt.is_correct == False)  # noqa: E712
                        .order_by(QuizAttempt.attempted_at.desc())
                        .limit(20)
                    ).all()
                )

            if not wrong_attempts:
                return "✅ 暂无错题记录"

            lines = ["## ❌ 错题回顾"]
            for i, a in enumerate(wrong_attempts[:10], 1):
                q = s.get(QuizQuestion, a.question_id)
                stem = q.stem if q else "(题目已删除)"
                lines.append(f"\n### 第 {i} 题")
                lines.append(f"**题目**：{stem}")
                lines.append(f"**你的答案**：{a.user_answer}")
                if a.error_type and a.error_type != "none":
                    type_labels = {
                        "concept_gap": "🔴 概念盲区",
                        "calculation_error": "🟠 计算失误",
                        "misread": "🟡 审题错误",
                        "incomplete": "🟢 回答不完整",
                    }
                    label = type_labels.get(a.error_type, a.error_type)
                    lines.append(f"**错误类型**：{label}")
                    if a.error_detail:
                        lines.append(f"→ {a.error_detail}")
                if a.response_time_ms:
                    lines.append(f"**用时**：{self._format_ms(a.response_time_ms)}")
                if a.feedback:
                    lines.append(f"**解析**：{a.feedback}")

            md = "\n".join(lines)
            return f"共 {len(wrong_attempts)} 道错题（显示最近 10 道）\n\n{md}"
        except Exception as e:
            logger.exception("错题回顾失败")
            return f"❌ 加载错题失败: {e}"
