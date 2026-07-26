"""学习工作台 (从零重写, 干净可靠版)。

设计原则：
    1. 全部事件用普通函数 return (不用 generator, 不用 @gr.render)
    2. UI 组件只创建一次, 事件绑定到 UI 中的组件实例
    3. demo.load() 在页面加载后自动填充项目下拉框
    4. 三栏布局: 左(项目+课程) / 中(内容+笔记+资料) / 右(AI对话)

三栏每列内部独立滚动, 高度限制为视窗高度。
"""

from __future__ import annotations

import logging

import gradio as gr
from ktem.app import BasePage
from ktem.db.engine import engine
from sqlmodel import Session, select

from learning_ext.db.models import (
    KnowledgeEdge,
    KnowledgeNode,
    LearningProject,
    NodeResource,
    Task,
)
from learning_ext.notes import (
    explain_term,
    fetch_preview,
    generate_resources,
    get_note,
    get_resources,
    save_note,
    save_resources_to_db,
)
from learning_ext.progress.study import (
    STATUS_LEARNING,
    STATUS_MASTERED,
    STATUS_PENDING,
    STATUS_SKIPPED,
    generate_node_summary_to_db,
    generate_practice_lesson_to_db,
    generate_summaries_background,
    get_practice_task,
    get_next_learnable_nodes,
    get_nodes_without_content,
    get_project_progress,
    is_content_valid,
    sort_nodes_by_code,
    regenerate_all_content,
    set_node_status,
)
from learning_ext.progress.audit import audit_node_content

logger = logging.getLogger(__name__)

STATUS_LABEL = {
    STATUS_PENDING: "⏳待学",
    STATUS_LEARNING: "📖学习中",
    STATUS_MASTERED: "✅已掌握",
    "weak": "⚠️薄弱",
    STATUS_SKIPPED: "⏭跳过",
}
STAGE_NAMES = {"base": "🌱 基础", "strengthen": "💪 强化", "sprint": "🔥 冲刺"}

RESOURCE_ICON = {
    "doc": "📄",
    "html": "🌐",
    "pdf": "📕",
    "video": "🎬",
    "book": "📖",
    "article": "📰",
    "tool": "🔧",
    "search": "🔍",
    "summary": "🧠",
}

RESOURCE_EMPTY_MD = "*点「拉取参考资料」自动抓取本节正文引用来源*"

# 划词解释主脚本由 custom_app.py 内联到 Gradio 初始模板。这里保留 Gradio
# 事件侧的轻量兜底: 如果事件 JS 可用, 重新确认监听器已安装。
WORD_LOOKUP_JS = """
function(...args){
  if (window.__leInstallWordLookup) window.__leInstallWordLookup();
  return args;
}
"""

WORKBENCH_CSS = """
<style>
#learning-workbench-tab {
    max-width: none !important;
    width: 100% !important;
}
#learning-workbench-tab > .tabitem {
    max-width: none !important;
    width: 100% !important;
}
#le-workbench-row {
    display: flex !important;
    align-items: stretch !important;
    gap: 12px !important;
    flex-wrap: nowrap !important;
    overflow-x: hidden !important;
}
#le-left-col, #le-center-col, #le-right-col {
    height: calc(100vh - 160px) !important;
    max-height: calc(100vh - 160px) !important;
    min-height: 500px !important;
    min-width: 0 !important;
    overflow-y: auto !important;
    overflow-x: hidden !important;
    padding-right: 4px !important;
    flex-wrap: nowrap !important;
    align-content: stretch !important;
}
#le-left-col {
    min-width: 300px !important;
}
#le-center-col {
    flex-direction: column !important;
    min-width: 400px !important;
}
#le-right-col {
    min-width: 430px !important;
}
#le-center-col > * {
    flex: 0 0 auto !important;
    width: 100% !important;
    max-width: 100% !important;
    min-width: 0 !important;
}
#le-content-tabs, #le-guide-md {
    width: 100% !important;
    max-width: 100% !important;
    min-width: 0 !important;
}
#le-term-result {
    display: none !important;
}
#le-guide-md {
    overflow-wrap: anywhere !important;
    word-break: break-word !important;
}
#le-selected-term {
    position: absolute !important;
    width: 1px !important;
    height: 1px !important;
    opacity: 0 !important;
    overflow: hidden !important;
    pointer-events: none !important;
}
#le-left-col::-webkit-scrollbar, #le-center-col::-webkit-scrollbar, #le-right-col::-webkit-scrollbar {
    width: 6px;
}
#le-left-col::-webkit-scrollbar-thumb, #le-center-col::-webkit-scrollbar-thumb, #le-right-col::-webkit-scrollbar-thumb {
    background: #D1D5DB;
    border-radius: 3px;
}
#le-mem-hint {
    font-size: 12px !important;
    color: #4F46E5 !important;
    background: #EEF2FF !important;
    padding: 4px 8px !important;
    border-radius: 4px !important;
    margin: 4px 0 !important;
    line-height: 1.4 !important;
}
#le-node-header {
    margin: 8px 0 !important;
    font-size: 18px !important;
    font-weight: 700 !important;
    color: #111827 !important;
}
#le-prereq-accordion {
    margin: 8px 0 !important;
}
#le-teaching-label {
    font-size: 14px !important;
    font-weight: 600 !important;
    color: #374151 !important;
    margin: 12px 0 4px !important;
}
/* ---- 对话模式按钮组 ---- */
.le-chat-mode-btn {
    border-radius: 20px !important;
    font-size: 12px !important;
    padding: 4px 12px !important;
    transition: all 0.2s !important;
}
.le-show-chain label {
    font-size: 12px !important;
    white-space: nowrap !important;
}
#le-deep-mode-accordion {
    margin: 8px 0 !important;
}
#le-chatbot {
    border-radius: 12px !important;
}
</style>
"""


class StudyWorkbenchPage(BasePage):
    """学习工作台"""

    def __init__(self, app):
        super().__init__(app)
        # 仅声明 gr.State, 业务函数都是普通函数
        self.current_node_id = gr.State(None)
        self.current_project_id = gr.State(None)
        self._user_id = gr.State("default")
        self._chat_history = gr.State([])
        self._active_session_id = gr.State(None)
        self._current_mode = gr.State("chat")  # 当前对话模式

    # ==================== UI 构建 ====================

    def on_building_ui(self):
        gr.HTML(WORKBENCH_CSS)
        gr.Markdown("# 📚 学习工作台")

        with gr.Row(equal_height=True, elem_id="le-workbench-row"):
            # ============ 左列: 项目 + 课程列表 ============
            with gr.Column(scale=2, min_width=300, elem_id="le-left-col"):
                gr.Markdown("### 📂 项目")
                with gr.Row():
                    self.project_id = gr.Dropdown(
                        label="",
                        choices=[],
                        value=None,
                        scale=3,
                        interactive=True,
                        show_label=False,
                        elem_id="le-workbench-project-id",
                    )
                    self.refresh_btn = gr.Button("🔄", scale=1, size="sm")

                self.progress_display = gr.Markdown("", elem_classes=["le-progress"])

                # 📋 今日任务面板（Duolingo 风格）
                with gr.Accordion("📋 今日任务", open=False, elem_id="le-today-tasks"):
                    self.today_tasks_md = gr.Markdown(
                        "*选择项目后显示今日学习任务*",
                        elem_id="le-today-tasks-content",
                    )

                with gr.Accordion("🔧 开发环境", open=False, elem_id="le-env-accordion"):
                    self.env_status = gr.Markdown("")
                    with gr.Row():
                        self.preview_env_btn = gr.Button("👁 预览环境清单", size="sm")
                        self.auto_setup_btn = gr.Button(
                            "🤖 执行自动配置", size="sm"
                        )
                        self.apply_env_btn = gr.Button("✅已配好", size="sm")
                    self.env_preview = gr.Markdown(
                        "*编程类选题会显示需要安装的软件/工具。点击「预览」查看。*"
                    )
                    self.auto_setup_output = gr.Code(
                        label="执行日志",
                        language="shell",
                        visible=False,
                        interactive=False,
                    )
                    with gr.Row():
                        self.confirm_setup_btn = gr.Button(
                            "🤖 确认并执行", variant="primary", size="sm", visible=False
                        )
                        self.cancel_setup_btn = gr.Button(
                            "❌ 取消", variant="stop", size="sm", visible=False
                        )

                gr.Markdown("### 📋 课程列表")
                self.course_drop = gr.Dropdown(
                    label="选择知识点（按阶段分组）",
                    choices=[],
                    value=None,
                    interactive=True,
                    elem_id="le-workbench-course-id",
                )
                self.view_btn = gr.Button("📖 查看课程", variant="primary", size="sm")
                self.load_list_btn = gr.Button("🔁 刷新列表", size="sm")

                # ===== 添加课程 =====
                with gr.Accordion("➕ 添加课程", open=False):
                    self.add_title = gr.Textbox(
                        label="课程标题",
                        placeholder="如：分布式训练进阶",
                        show_label=True,
                        lines=1,
                    )
                    with gr.Row():
                        self.add_stage = gr.Dropdown(
                            label="阶段",
                            choices=[
                                ("🌱 基础", "base"),
                                ("💪 强化", "strengthen"),
                                ("🔥 冲刺", "sprint"),
                            ],
                            value="base",
                            show_label=True,
                        )
                        self.add_code = gr.Textbox(
                            label="编号(可选)",
                            placeholder="如：1.6",
                            show_label=True,
                            lines=1,
                        )
                    with gr.Row():
                        self.add_difficulty = gr.Slider(
                            label="难度",
                            minimum=1,
                            maximum=5,
                            value=3,
                            step=1,
                        )
                        self.add_hours = gr.Number(
                            label="预估学时", value=2, precision=0
                        )
                    self.add_desc = gr.Textbox(
                        label="课程描述/说明",
                        placeholder="这个课程要学什么...",
                        show_label=True,
                        lines=2,
                    )
                    with gr.Row():
                        self.add_ai_btn = gr.Button(
                            "🤖 AI生成教学内容", variant="secondary", size="sm"
                        )
                        self.add_btn = gr.Button(
                            "💾 添加课程", variant="primary", size="sm"
                        )
                    self.add_status = gr.Markdown("")

            # ============ 中列: 学习内容 ============
            with gr.Column(scale=5, min_width=400, elem_id="le-center-col"):
                # 划词解释隐藏输入框 + 浮窗触发
                self.selected_term = gr.Textbox(
                    elem_id="le-selected-term",
                    visible=True,
                    interactive=True,
                    show_label=False,
                )

                # ---- 节点标题行（大字号 + 状态徽章） ----
                self.node_header_html = gr.HTML(
                    "*选择左侧课程即可加载*",
                    elem_id="le-node-header",
                )

                # ---- 前置知识折叠区 ----
                with gr.Accordion("📌 前置知识", open=False, elem_id="le-prereq-accordion"):
                    self.prereq_md = gr.Markdown("", elem_id="le-prereq-content")

                # ---- 教学内容（直接展开，不藏 Tab） ----
                gr.Markdown("### 📖 本节教材", elem_id="le-teaching-label")
                self.node_guide = gr.Markdown(
                    "", elem_id="le-guide-md", elem_classes=["le-lookup-zone"]
                )

                # ---- 次级 Tab：实操 / 笔记 / 资料 ----
                with gr.Tabs(elem_id="le-content-tabs"):
                    with gr.TabItem("🧪 实操课程", elem_id="le-practice-zone"):
                        gr.Markdown(
                            "> 高难度或偏实操课程会自动生成流程、代码、验收标准和排错清单。"
                        )
                        with gr.Row():
                            self.gen_practice_btn = gr.Button(
                                "🧪 生成实操课程", size="sm"
                            )
                            self.gen_practice_status = gr.Markdown("")
                        self.practice_md = gr.Markdown(
                            "*本节暂无实操课程。高难/实操内容会自动生成，也可以点击按钮手动生成。*"
                        )

                    with gr.TabItem("📝 我的笔记", elem_id="le-note-zone"):
                        gr.Markdown(
                            "> 记录笔记, 会自动保存到当前知识点。支持 Markdown。"
                        )
                        self.note_input = gr.Textbox(
                            label="笔记",
                            placeholder="记录理解、疑问、总结...",
                            lines=12,
                            show_label=False,
                        )
                        with gr.Row():
                            self.save_note_btn = gr.Button(
                                "💾 保存笔记", variant="primary", size="sm"
                            )
                            self.note_status = gr.Markdown("")

                    with gr.TabItem("📚 参考资料", elem_id="le-resource-zone"):
                        gr.Markdown(
                            "> AI 会拉取本节正文用到的参考来源，优先保存 PDF，其次保存网页 HTML。"
                        )
                        with gr.Row():
                            self.gen_resources_btn = gr.Button(
                                "🤖 拉取参考资料", size="sm"
                            )
                            self.gen_resources_status = gr.Markdown("")
                        self.resources_md = gr.Markdown(
                            RESOURCE_EMPTY_MD
                        )
                        with gr.Accordion("手动抓取单个 URL", open=False):
                            self.resource_preview_url = gr.Textbox(
                                label="URL",
                                placeholder="https://...",
                                scale=3,
                                show_label=False,
                            )
                            self.preview_btn = gr.Button(
                                "👁 抓取正文", scale=1, size="sm"
                            )
                            self.resource_preview = gr.Markdown("")

                # ---- 本节操作按钮 ----
                with gr.Row():
                    self.regen_node_btn = gr.Button(
                        "🔄 重新生成本节", variant="secondary", size="sm"
                    )
                    self.audit_node_btn = gr.Button(
                        "🧭 审计本节完整性", variant="secondary", size="sm"
                    )
                self.regen_node_status = gr.Markdown("")

                with gr.Accordion("🧭 完整性审计报告", open=False):
                    self.audit_node_output = gr.Markdown(
                        "*点击「审计本节完整性」，让 AI 检查本节是否讲全、讲深、是否需要拆分或补充。*"
                    )

                # ---- 底部操作栏：导航 + 状态标记 ----
                gr.Markdown("---")
                with gr.Row(equal_height=True):
                    self.prev_btn = gr.Button("← 上节", variant="secondary", size="sm")
                    self.start_btn = gr.Button(
                        "🚀 学习中", variant="secondary", size="sm"
                    )
                    self.master_btn = gr.Button(
                        "✅ 已掌握", variant="primary", size="sm"
                    )
                    self.skip_btn = gr.Button("⏭ 跳过", variant="secondary", size="sm")
                    self.next_btn = gr.Button("下节 →", variant="secondary", size="sm")
                self.action_status = gr.Markdown("")

            # ============ 右列: AI 助教对话 ============
            with gr.Column(scale=3, min_width=400, elem_id="le-right-col"):
                gr.Markdown(
                    "### 💬 AI 助教\n"
                    '<span style="color:#6B7280;font-size:12px;">深入探讨、纠正教学内容、补充知识。</span>'
                )

                # ---- 模式选择：用按钮组而非下拉框 ----
                # 普通答疑 / 多 Agent 是"轻量模式"，常驻显示
                with gr.Row():
                    self.mode_chat_btn = gr.Button(
                        "💡 答疑", variant="secondary", size="sm",
                        elem_classes=["le-chat-mode-btn"],
                    )
                    self.mode_multiagent_btn = gr.Button(
                        "🤖 多 Agent", variant="secondary", size="sm",
                        elem_classes=["le-chat-mode-btn"],
                    )
                    self.show_chain = gr.Checkbox(
                        label="显示思考过程", value=False,
                        elem_classes=["le-show-chain"],
                    )
                # 费曼 / 苏格拉底是"深度模式"，折叠在 Accordion 里
                with gr.Accordion("🧠 深度对话模式", open=False, elem_id="le-deep-mode-accordion"):
                    with gr.Row():
                        self.mode_feynman_btn = gr.Button(
                            "🧑‍🏫 费曼", variant="secondary", size="sm",
                            elem_classes=["le-chat-mode-btn"],
                        )
                        self.mode_socrates_btn = gr.Button(
                            "🤔 苏格拉底", variant="secondary", size="sm",
                            elem_classes=["le-chat-mode-btn"],
                        )
                    # 费曼专属按钮（选中费曼时显示）
                    self.feynman_finish_btn = gr.Button(
                        "🎓 结束费曼，总结薄弱点", variant="primary", size="sm",
                        visible=False,
                        elem_id="le-feynman-finish",
                    )
                    self.feynman_status = gr.Markdown("", visible=False)

                self.chatbot = gr.Chatbot(
                    label="",
                    height=400,
                    show_label=False,
                    type="messages",
                    elem_id="le-chatbot",
                )
                # 记忆激活提示标签
                self.mem_hint_md = gr.Markdown("", elem_id="le-mem-hint")
                self.chat_input = gr.Textbox(
                    label="",
                    placeholder="基于当前知识点提问...",
                    show_label=False,
                    lines=2,
                    elem_id="le-chat-input",
                )
                with gr.Row():
                    self.chat_send_btn = gr.Button("发送", variant="primary", size="sm")
                    self.chat_clear_btn = gr.Button("清空", size="sm")
                self.append_chat_to_lesson_btn = gr.Button(
                    "➕ 并入本节正文", variant="secondary", size="sm"
                )
                self.append_chat_status = gr.Markdown("")
                self.feynman_finish_btn.click(
                    fn=self._feynman_finish,
                    inputs=[self.current_node_id, self.current_project_id, self._chat_history],
                    outputs=[self.feynman_status],
                ).then(
                    fn=lambda: (gr.update(visible=False), gr.update(visible=False)),
                    outputs=[self.feynman_finish_btn, self.feynman_status],
                )

    # ==================== 事件绑定 ====================

    def on_register_events(self):
        # 项目变化: 刷新进度 + 课程下拉框 + 环境状态 + 今日任务
        project_outputs = [
            self.progress_display,
            self.course_drop,
            self.current_project_id,
            self.env_status,
            self.today_tasks_md,
        ]
        self.project_id.change(
            fn=self._on_project_change,
            inputs=[self.project_id],
            outputs=project_outputs,
        )
        # 工作台项目选择 → 持久化到 localStorage
        self.project_id.change(
            fn=None,
            inputs=[],
            outputs=[],
            js="""(val)=>{try{var s;try{s=JSON.parse(localStorage.getItem('le_state'))||{}}catch(e){s={}};s.workbench=s.workbench||{};s.workbench.project_id=val||null;localStorage.setItem('le_state',JSON.stringify(s))}catch(e){}}""",
        )
        # 工作台课程选择 → 持久化
        self.course_drop.change(
            fn=None,
            inputs=[],
            outputs=[],
            js="""(val)=>{try{var s;try{s=JSON.parse(localStorage.getItem('le_state'))||{}}catch(e){s={}};s.workbench=s.workbench||{};s.workbench.course=val||null;localStorage.setItem('le_state',JSON.stringify(s))}catch(e){}}""",
        )
        self.refresh_btn.click(
            fn=self._refresh_projects,
            outputs=[self.project_id],
        ).then(
            fn=self._on_project_change,
            inputs=[self.project_id],
            outputs=project_outputs,
        )
        self.load_list_btn.click(
            fn=self._on_project_change,
            inputs=[self.current_project_id],
            outputs=project_outputs,
        )

        # 课程选择: Dropdown 选课后点「查看课程」按钮加载内容 (解耦: 项目变更不清空内容)
        view_outputs = [
            self.current_node_id,
            self.node_header_html,
            self.prereq_md,
            self.node_guide,
            self.practice_md,
            self.note_input,
            self.resources_md,
            self.chatbot,
            self._chat_history,
        ]
        self.view_btn.click(
            fn=self._on_node_select,
            inputs=[self.course_drop],
            outputs=view_outputs,
        )
        self.course_drop.change(
            fn=self._on_course_change,
            inputs=[self.course_drop],
            outputs=view_outputs,
        )

        # 环境配置
        self.preview_env_btn.click(
            fn=self._preview_env,
            inputs=[self.current_project_id],
            outputs=[self.env_preview, self.env_status],
        )
        self.auto_setup_btn.click(
            fn=self._auto_setup,
            inputs=[self.current_project_id],
            outputs=[self.auto_setup_output, self.env_status],
        ).then(
            fn=lambda: (gr.update(visible=True), gr.update(visible=True)),
            outputs=[self.confirm_setup_btn, self.cancel_setup_btn],
        )
        self.confirm_setup_btn.click(
            fn=self._confirm_and_setup,
            inputs=[self.current_project_id],
            outputs=[self.auto_setup_output, self.env_status],
        ).then(
            fn=lambda: (gr.update(visible=False), gr.update(visible=False)),
            outputs=[self.confirm_setup_btn, self.cancel_setup_btn],
        )
        self.cancel_setup_btn.click(
            fn=lambda: (gr.update(visible=False), gr.update(visible=False)),
            outputs=[self.confirm_setup_btn, self.cancel_setup_btn],
        )
        self.apply_env_btn.click(
            fn=self._apply_env,
            inputs=[self.current_project_id],
            outputs=[self.env_status],
        )

        # 重新生成
        self.regen_node_btn.click(
            fn=self._regen_current_node,
            inputs=[self.current_node_id, self.current_project_id],
            outputs=[self.regen_node_status, self.node_header_html, self.prereq_md, self.node_guide],
        )
        self.audit_node_btn.click(
            fn=self._audit_current_node,
            inputs=[self.current_node_id],
            outputs=[self.audit_node_output],
        )

        # 笔记
        self.save_note_btn.click(
            fn=self._save_note,
            inputs=[self.current_node_id, self.current_project_id, self.note_input],
            outputs=[self.note_status],
        )

        # 实操课程
        self.gen_practice_btn.click(
            fn=self._gen_practice_lesson,
            inputs=[self.current_node_id, self.current_project_id],
            outputs=[self.practice_md, self.gen_practice_status],
        )

        # 参考资料
        self.gen_resources_btn.click(
            fn=self._gen_resources,
            inputs=[self.current_node_id, self.current_project_id],
            outputs=[self.resources_md, self.gen_resources_status],
        )
        self.preview_btn.click(
            fn=self._preview_resource,
            inputs=[self.resource_preview_url],
            outputs=[self.resource_preview],
        )

        # 划词解释 — 已移除（浮窗由 JS 独立处理，无需 Gradio 事件绑定）

        # ---- AI 对话：模式按钮 + 发送 ----
        # 每个模式按钮都绑定同一个 _chat_send，但传入不同的 mode
        self.mode_chat_btn.click(
            fn=lambda: ("chat", gr.update(variant="primary"), gr.update(variant="secondary"), gr.update(variant="secondary"), gr.update(variant="secondary")),
            outputs=[self._current_mode, self.mode_chat_btn, self.mode_multiagent_btn, self.mode_feynman_btn, self.mode_socrates_btn],
        )
        self.mode_multiagent_btn.click(
            fn=lambda: ("multiagent", gr.update(variant="secondary"), gr.update(variant="primary"), gr.update(variant="secondary"), gr.update(variant="secondary")),
            outputs=[self._current_mode, self.mode_chat_btn, self.mode_multiagent_btn, self.mode_feynman_btn, self.mode_socrates_btn],
        )
        self.mode_feynman_btn.click(
            fn=lambda: ("feynman", gr.update(variant="secondary"), gr.update(variant="secondary"), gr.update(variant="primary"), gr.update(variant="secondary")),
            outputs=[self._current_mode, self.mode_chat_btn, self.mode_multiagent_btn, self.mode_feynman_btn, self.mode_socrates_btn],
        )
        self.mode_socrates_btn.click(
            fn=lambda: ("socrates", gr.update(variant="secondary"), gr.update(variant="secondary"), gr.update(variant="secondary"), gr.update(variant="primary")),
            outputs=[self._current_mode, self.mode_chat_btn, self.mode_multiagent_btn, self.mode_feynman_btn, self.mode_socrates_btn],
        )

        # 发送消息（使用当前选中的模式）
        self.chat_send_btn.click(
            fn=self._chat_send,
            inputs=[self.chat_input, self.current_node_id, self._chat_history, self._current_mode, self.show_chain, self._user_id],
            outputs=[self.chatbot, self.mem_hint_md, self._chat_history, self.chat_input, self.feynman_finish_btn, self.feynman_status],
        )
        self.chat_input.submit(
            fn=self._chat_send,
            inputs=[self.chat_input, self.current_node_id, self._chat_history, self._current_mode, self.show_chain, self._user_id],
            outputs=[self.chatbot, self.mem_hint_md, self._chat_history, self.chat_input, self.feynman_finish_btn, self.feynman_status],
        )
        self.chat_clear_btn.click(
            fn=lambda: ([], "", [], "", gr.update(visible=False), ""),
            outputs=[self.chatbot, self.mem_hint_md, self._chat_history, self.chat_input, self.feynman_finish_btn, self.feynman_status],
        )
        self.append_chat_to_lesson_btn.click(
            fn=self._append_last_assistant_to_node,
            inputs=[self.current_node_id, self._chat_history],
            outputs=[self.node_guide, self.append_chat_status],
        )

        # 添加课程
        add_outputs = [self.add_status, self.course_drop, self.progress_display]
        self.add_btn.click(
            fn=self._add_node,
            inputs=[
                self.current_project_id,
                self.add_title,
                self.add_desc,
                self.add_stage,
                self.add_code,
                self.add_difficulty,
                self.add_hours,
            ],
            outputs=add_outputs,
        )
        # AI 生成教学内容后直接添加
        self.add_ai_btn.click(
            fn=self._add_node_with_ai,
            inputs=[
                self.current_project_id,
                self.add_title,
                self.add_desc,
                self.add_stage,
                self.add_code,
                self.add_difficulty,
                self.add_hours,
            ],
            outputs=add_outputs,
        )

        # 状态操作: 刷新进度 + 3个课程下拉框
        status_outputs = [
            self.action_status,
            self.progress_display,
            self.course_drop,
        ]
        self.start_btn.click(
            fn=lambda nid: self._set_status(nid, STATUS_LEARNING),
            inputs=[self.current_node_id],
            outputs=status_outputs,
        )
        self.master_btn.click(
            fn=lambda nid: self._set_status(nid, STATUS_MASTERED),
            inputs=[self.current_node_id],
            outputs=status_outputs,
        )
        self.skip_btn.click(
            fn=lambda nid: self._set_status(nid, STATUS_SKIPPED),
            inputs=[self.current_node_id],
            outputs=status_outputs,
        )
        # 上节/下节导航
        self.prev_btn.click(
            fn=self._navigate_node,
            inputs=[self.current_project_id, self.current_node_id],
            outputs=[
                self.current_node_id,
                self.node_header_html,
                self.prereq_md,
                self.node_guide,
                self.practice_md,
                self.note_input,
                self.resources_md,
                self.chatbot,
                self._chat_history,
            ],
        )
        self.next_btn.click(
            fn=self._navigate_node,
            inputs=[self.current_project_id, self.current_node_id],
            outputs=[
                self.current_node_id,
                self.node_header_html,
                self.prereq_md,
                self.node_guide,
                self.practice_md,
                self.note_input,
                self.resources_md,
                self.chatbot,
                self._chat_history,
            ],
        )

        # 页面加载后自动初始化: 填充项目+课程+预加载第一节内容
        load_outputs = [
            self.project_id,  # 0: 项目下拉框
            self.progress_display,  # 1: 进度
            self.course_drop,  # 2: 课程下拉框
            self.current_project_id,  # 3
            self.env_status,  # 4
            self.current_node_id,  # 5: 预加载的节点 id
            self.node_header_html,  # 6: 节点标题 HTML
            self.prereq_md,  # 7: 前置知识
            self.node_guide,  # 8: 教学内容
            self.practice_md,  # 9: 实操课程
            self.note_input,  # 10: 笔记
            self.resources_md,  # 11: 参考资料
            self.chatbot,  # 12
            self._chat_history,  # 13
        ]
        try:
            self._app.app.load(
                fn=self._auto_init,
                outputs=load_outputs,
                js=WORD_LOOKUP_JS,
            )
        except Exception as e:
            logger.warning(f"demo.load 注册失败: {e}")

    # ==================== 业务函数 ====================

    @staticmethod
    def _build_node_header_html(node, proj):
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

    @staticmethod
    def _build_prereq_markdown(session, node) -> str:
        """构建前置知识折叠区内容。"""
        edges = session.exec(
            select(KnowledgeEdge)
            .where(KnowledgeEdge.project_id == node.project_id)
            .where(KnowledgeEdge.source_id == node.id)
        ).all()
        if not edges:
            return "*无明确前置知识*"

        prereqs = []
        for e in edges:
            target = session.get(KnowledgeNode, e.target_id)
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

    def _build_progress_md(self, prog):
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

    def _build_nodes_data(self, session, pid):
        nodes = session.exec(
            select(KnowledgeNode)
            .where(KnowledgeNode.project_id == pid)
        ).all()
        learnable_ids = {n.id for n in get_next_learnable_nodes(session, pid, limit=50)}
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

    def _build_drop_choices(self, nodes_data):
        """构建单个 Dropdown 的全部选项列表 (按阶段分组, 带状态图标)。"""
        choices = []
        stages_order = ["base", "strengthen", "sprint"]
        grouped: dict[str, list] = {}
        for n in nodes_data:
            grouped.setdefault(n.get("stage", "base"), []).append(n)
        for stage_key in stages_order:
            ns = grouped.get(stage_key, [])
            if not ns:
                continue
            # 添加阶段分隔标题 (作为不可选项, value 留空)
            choices.append(
                (f"──── {STAGE_NAMES.get(stage_key, stage_key)} ────", "__stage__")
            )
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
                label = (
                    f"  {icon}{content_mark} [{n.get('code', '')}] {n.get('title', '')}"
                )
                choices.append((label, str(n.get("id", 0))))
        return choices

    def _load_env(self, session, pid):
        env_task = session.exec(
            select(Task).where(Task.project_id == pid).where(Task.task_type == "env")
        ).first()
        if env_task:
            return env_task.description or "", (
                "✅ 环境已配置" if env_task.status == "done" else "⚠️ 环境待配置"
            )
        return "", ""

    def _render_resources_md(self, resources):
        lines = []
        for r in resources:
            if r.rtype == "summary":
                continue
            icon = RESOURCE_ICON.get(r.rtype, "📄")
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

    def _render_practice_md(self, task):
        if not task or not task.description:
            return "*本节暂无实操课程。高难/实操内容会自动生成，也可以点击「🧪 生成实操课程」。*"
        return task.description

    # ---- 自动初始化 (页面加载时执行, 预加载第一节内容) ----
    def _auto_init(self):
        """页面加载后: 填充项目/课程下拉框 + 预加载第一个可学节点的教学内容。"""
        try:
            with Session(engine) as s:
                projs = s.exec(
                    select(LearningProject).order_by(LearningProject.id.desc())
                ).all()
                if not projs:
                    return [
                        gr.update(), "", gr.update(), None, "",
                        None, "*请先创建学习路线*", "", "", "",
                        "*本节暂无实操课程。*", "", RESOURCE_EMPTY_MD,
                        [], [],
                    ]
                pid = projs[0].id
                dd_update = gr.update(
                    choices=[(f"#{p.id} {p.title[:30]}", str(p.id)) for p in projs],
                    value=str(pid),
                )
                prog = get_project_progress(s, pid)
                progress_md = self._build_progress_md(prog)
                env_md, env_status = self._load_env(s, pid)
                nodes_data = self._build_nodes_data(s, pid)
                course_c = self._build_drop_choices(nodes_data)

                # 预加载第一个节点的内容
                first_node_id = None
                header_html = "*选择课程开始学习*"
                prereq_md = ""
                guide = ""
                practice_md = "*本节暂无实操课程。*"
                note_content = ""
                res_md = RESOURCE_EMPTY_MD
                if nodes_data:
                    first = nodes_data[0]
                    first_node_id = first["id"]
                    node = s.get(KnowledgeNode, first_node_id)
                    if node:
                        proj = s.get(LearningProject, pid)
                        header_html = self._build_node_header_html(node, proj)
                        prereq_md = self._build_prereq_markdown(s, node)
                        guide = node.description or ""
                        if is_content_valid(guide):
                            guide = self._truncate_guide(guide)
                        else:
                            guide = "⏳ 本节教学内容正在生成中，请稍候..."
                            threading.Thread(
                                target=self._async_generate_content,
                                args=(first_node_id, proj.topic if proj else "", ""),
                                daemon=True,
                                name=f"le-async-init-{first_node_id}",
                            ).start()
                        practice_md = self._render_practice_md(
                            get_practice_task(s, first_node_id)
                        )
                        note = get_note(s, first_node_id)
                        note_content = note.content if note else ""
                        resources = get_resources(s, first_node_id)
                        if resources:
                            res_md = self._render_resources_md(resources)
                        else:
                            res_md = self._ensure_resources_background(
                                first_node_id, pid
                            )
                        # 恢复对话历史
                        try:
                            from learning_ext.memory.conversation import (
                                ConversationService,
                            )

                            chatbot_history = ConversationService(
                                engine
                            ).resume_session(
                                "default", pid, first_node_id, mode="chat", limit=50
                            )
                        except Exception:
                            chatbot_history = []
                # 选中第一个节点
                course_update = gr.update(
                    choices=course_c,
                    value=str(first_node_id) if first_node_id else None,
                )

                logger.info(
                    f"[工作台] _auto_init 完成: 项目#{pid}, 预加载节点#{first_node_id}"
                )

                return [
                    dd_update,  # 0: 项目下拉框
                    progress_md,  # 1: 进度
                    course_update,  # 2: 课程下拉框
                    pid,  # 3: current_project_id
                    env_status,  # 4: 环境状态
                    first_node_id,  # 5: current_node_id
                    header_html,  # 6: 节点标题 HTML
                    prereq_md,  # 7: 前置知识
                    guide,  # 8: 教学内容
                    practice_md,  # 9: 实操课程
                    note_content,  # 10: 笔记
                    res_md,  # 11: 参考资料
                    chatbot_history,  # 12: chatbot (恢复历史)
                    chatbot_history,  # 13: chat history
                ]
        except Exception as e:
            logger.exception("_auto_init 失败")
            return [
                gr.update(), "", gr.update(), None, "",
                None, "*加载失败*", "", "", "",
                "*本节暂无实操课程。*", "", RESOURCE_EMPTY_MD,
                [], [],
            ]

    # ---- 项目相关 ----
    def _refresh_projects(self):
        try:
            with Session(engine) as session:
                projects = session.exec(
                    select(LearningProject).order_by(LearningProject.id.desc())
                ).all()
                choices = [(f"#{p.id} {p.title[:30]}", str(p.id)) for p in projects]
                cur = str(projects[0].id) if projects else None
                return gr.update(choices=choices, value=cur)
        except Exception:
            return gr.update()

    def _on_project_change(self, project_id):
        if not project_id:
            return "*请先选择项目*", gr.update(), None, "", ""
        try:
            pid = int(project_id)
        except (ValueError, TypeError):
            return "*ID无效*", gr.update(), None, "", ""
        with Session(engine) as session:
            prog = get_project_progress(session, pid)
            progress_md = self._build_progress_md(prog)
            env_md, env_status = self._load_env(session, pid)
            nodes_data = self._build_nodes_data(session, pid)
            today_tasks = self._build_today_tasks(session, pid)
        course_c = self._build_drop_choices(nodes_data)
        return (
            progress_md,
            gr.update(choices=course_c, value=None),
            pid,
            env_status,
            today_tasks,
        )

    @staticmethod
    def _build_today_tasks(session, project_id):
        """构建「今日任务」面板内容（Duolingo 风格）。"""
        try:
            from learning_ext.fsrs_review.service import get_review_stats

            nodes = session.exec(
                select(KnowledgeNode).where(KnowledgeNode.project_id == project_id)
            ).all()
            total = len(nodes)
            mastered = sum(1 for n in nodes if n.status == STATUS_MASTERED)
            pending = sum(1 for n in nodes if n.status == STATUS_PENDING)
            learning = sum(1 for n in nodes if n.status == STATUS_LEARNING)

            # 复习卡片
            try:
                stats = get_review_stats(session, "default", project_id=project_id)
                due_cards = stats.get('due_count', 0)
                new_cards = stats.get('new_cards', 0)
            except Exception:
                due_cards = 0
                new_cards = 0

            # 薄弱节点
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

    # ---- 节点导航（上节/下节） ----
    @staticmethod
    def _get_prev_next_nodes(session, project_id, current_node_id):
        """获取当前节点的上一个和下一个节点。"""
        nodes = session.exec(
            select(KnowledgeNode).where(KnowledgeNode.project_id == project_id)
        ).all()
        nodes = sort_nodes_by_code(list(nodes))
        ids = [n.id for n in nodes]
        if current_node_id not in ids:
            return None, None
        idx = ids.index(current_node_id)
        prev = nodes[idx - 1].id if idx > 0 else None
        nxt = nodes[idx + 1].id if idx < len(nodes) - 1 else None
        return prev, nxt

    def _navigate_node(self, project_id, current_node_id, direction="next"):
        """导航到上一个/下一个节点。"""
        if not project_id or not current_node_id:
            return tuple(gr.update() for _ in range(9))
        try:
            pid = int(project_id)
            nid = int(current_node_id)
            with Session(engine) as s:
                prev, nxt = self._get_prev_next_nodes(s, pid, nid)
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
                # 获取当前节点（即"上节"）的摘要，用于回顾提示
                prev_summary = ""
                cur_node = s.get(KnowledgeNode, nid)
                if cur_node and cur_node.description:
                    desc = cur_node.description.strip()
                    preview = desc[:300] if len(desc) > 300 else desc
                    prev_summary = (
                        f"\n> 📌 **上节回顾** [{cur_node.code}] {cur_node.title}\n"
                        f"> {preview}...\n\n---\n"
                    )
            # 复用 _on_node_select 的逻辑
            result = self._on_node_select(str(target_id))
            # 在上节回顾插入到教学内容前面
            if prev_summary and len(result) >= 4 and result[3]:
                updated_guide = prev_summary + result[3]
                result_list = list(result)
                result_list[3] = updated_guide
                return tuple(result_list)
            return result
        except Exception as e:
            logger.exception("节点导航失败")
            return tuple(gr.update() for _ in range(9))

    # ---- 添加课程 ----
    def _add_node(self, project_id, title, desc, stage, code, difficulty, hours):
        """添加课程 (不含 AI 教学内容, 后续可在工作台生成)。"""
        if not project_id:
            return "⚠️ 请先选择项目", gr.update(), gr.update()
        if not title or not title.strip():
            return "⚠️ 请输入课程标题", gr.update(), gr.update()
        try:
            from learning_ext.progress.study import add_node

            with Session(engine) as s:
                node = add_node(
                    s,
                    int(project_id),
                    title.strip(),
                    description=desc or "",
                    stage=stage or "base",
                    code=code or "",
                    difficulty=difficulty or 3,
                    est_hours=hours or 2,
                )
                pid = int(project_id)
                nodes_data = self._build_nodes_data(s, pid)
                course_c = self._build_drop_choices(nodes_data)
                prog = get_project_progress(s, pid)
                progress_md = self._build_progress_md(prog)
            return (
                f"✅ 已添加课程 [{node.code}] {node.title}。可选中它后点「🔄 重新生成本节」让 AI 生成教学内容。",
                gr.update(choices=course_c, value=str(node.id)),
                progress_md,
            )
        except Exception as e:
            return f"❌ 添加失败: {e}", gr.update(), gr.update()

    def _add_node_with_ai(
        self, project_id, title, desc, stage, code, difficulty, hours
    ):
        """添加课程并立即用 AI 生成教学内容 (同步等待约 30-60 秒)。"""
        if not project_id:
            return "⚠️ 请先选择项目", gr.update(), gr.update()
        if not title or not title.strip():
            return "⚠️ 请输入课程标题", gr.update(), gr.update()
        try:
            from learning_ext.progress.study import (
                add_node,
                generate_node_summary_to_db,
            )

            with Session(engine) as s:
                node = add_node(
                    s,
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
                proj = s.get(LearningProject, pid)
                topic = proj.topic if proj else ""
            # AI 生成教学内容
            ok = generate_node_summary_to_db(nid, topic)
            with Session(engine) as s:
                nodes_data = self._build_nodes_data(s, pid)
                course_c = self._build_drop_choices(nodes_data)
                prog = get_project_progress(s, pid)
                progress_md = self._build_progress_md(prog)
            if ok:
                msg = f"✅ 已添加课程 [{node.code}] {node.title} 并生成完整教学内容！"
            else:
                msg = f"✅ 已添加课程 [{node.code}] {node.title}，教学内容生成失败，可后续重试。"
            return msg, gr.update(choices=course_c, value=str(nid)), progress_md
        except Exception as e:
            return f"❌ 失败: {e}", gr.update(), gr.update()

    def _async_generate_content(self, node_id: int, topic: str, memory_hint: str):
        """后台线程：异步生成教学内容，完成后更新 UI。"""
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
                guide = self._truncate_guide(guide)
                if memory_hint:
                    guide = memory_hint + "\n\n---\n\n" + guide

                header_html = self._build_node_header_html(node, proj)
                prereq_md = self._build_prereq_markdown(s, node)

                # 恢复对话历史
                chatbot_history = []
                try:
                    chatbot_history = ConversationService(_engine).resume_session(
                        "default", node.project_id, node_id, mode="chat", limit=50
                    )
                except Exception:
                    pass

            # 通过 Gradio 的 state 更新机制通知 UI 刷新
            # 由于后台线程无法直接操作 Gradio 组件，
            # 我们使用一个技巧：在 _auto_init 中轮询检查节点是否有新内容
            # 更简单的做法是让用户手动刷新，或者在下次切换时自动获取
            logger.info(f"[后台] 内容生成完成 (node {node_id}), guide长度={len(guide)}")
        except Exception as e:
            logger.exception(f"[后台] 内容生成异常 (node {node_id}): {e}")

    # ---- 异步确保课程内容（已废弃，由 _on_node_select 内联处理） ----
    def _on_node_select(self, node_id):
        """「查看课程」按钮触发: 读取 Dropdown 选中的节点 ID, 加载教学内容。"""
        logger.info(f"[工作台] _on_node_select 被调用, node_id={node_id!r}")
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

        with Session(engine) as session:
            node = session.get(KnowledgeNode, nid)
            if not node:
                return None, "*知识点不存在*", "", "", "*本节暂无实操课程。*", "", RESOURCE_EMPTY_MD, [], []
            proj = session.get(LearningProject, node.project_id)
            header_html = self._build_node_header_html(node, proj)
            prereq_md = self._build_prereq_markdown(session, node)
            guide = node.description or ""
            practice = get_practice_task(session, nid)
            practice_md = self._render_practice_md(practice)
            note = get_note(session, nid)
            note_content = note.content if note else ""
            resources = get_resources(session, nid)
            res_md = (
                self._render_resources_md(resources)
                if resources
                else self._ensure_resources_background(nid, node.project_id)
            )
            topic = proj.topic if proj else ""

        # ---- 主动记忆提醒: 搜索历史记忆是否与当前节点相关 ----
        memory_hint = ""
        try:
            from learning_ext.memory.service import MemoryService
            from learning_ext.memory.provider import SQLiteMemoryProvider

            svc = MemoryService(SQLiteMemoryProvider(engine))
            mems = svc.search("default", node.title, limit=3)
            if mems:
                related = [m.content for m in mems[:2]]
                memory_hint = (
                    "\n\n> 🧠 **记忆激活**: 你之前学过相关内容\n"
                    + "\n".join(f"- {r}" for r in related)
                )
        except Exception:
            pass

        # ---- 异步确保课程内容（不阻塞 UI） ----
        if is_content_valid(guide):
            # 已有有效内容，直接截断返回
            guide = self._truncate_guide(guide)
            if memory_hint:
                guide = memory_hint + "\n\n---\n\n" + guide
        else:
            # 内容无效 → 先显示占位符，后台异步生成
            guide = "⏳ 本节教学内容正在生成中，请稍候..."
            # 启动后台线程生成（不阻塞 UI 响应）
            threading.Thread(
                target=self._async_generate_content,
                args=(nid, topic, memory_hint),
                daemon=True,
                name=f"le-async-gen-{nid}",
            ).start()

        # 恢复对话历史
        chatbot_history = []
        try:
            from learning_ext.memory.conversation import ConversationService

            chatbot_history = ConversationService(engine).resume_session(
                "default", node.project_id, nid, mode="chat", limit=50
            )
        except Exception:
            pass

        return nid, header_html, prereq_md, guide, practice_md, note_content, res_md, chatbot_history, chatbot_history

    def _on_course_change(self, node_id):
        if not node_id or node_id == "__stage__":
            return tuple(gr.update() for _ in range(9))
        return self._on_node_select(node_id)

    def _truncate_guide(self, guide: str, max_chars: int = 15000) -> str:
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

    # ---- 笔记 ----
    def _save_note(self, node_id, project_id, content):
        if not node_id:
            return "⚠️ 请先选择知识点"
        try:
            with Session(engine) as s:
                save_note(s, int(node_id), int(project_id), content)
            return "✅ 笔记已保存"
        except Exception as e:
            return f"❌ {e}"

    # ---- 实操课程 ----
    def _gen_practice_lesson(self, node_id, project_id):
        if not node_id:
            return "*请先选择知识点*", "⚠️ 请先选择知识点"
        try:
            with Session(engine) as s:
                node = s.get(KnowledgeNode, int(node_id))
                proj = s.get(LearningProject, int(project_id)) if project_id else None
                topic = proj.topic if proj else ""
            ok = generate_practice_lesson_to_db(int(node_id), topic, force=True)
            if not ok:
                return "*生成失败，请稍后重试。*", "❌ 生成失败"
            with Session(engine) as s:
                task = get_practice_task(s, int(node_id))
            return self._render_practice_md(task), "✅ 已生成实操课程"
        except Exception as e:
            return f"*生成失败: {e}*", f"❌ {e}"

    # ---- 参考资料 ----
    def _ensure_resources_background(self, node_id, project_id):
        if not node_id or not project_id:
            return RESOURCE_EMPTY_MD
        try:
            with Session(engine) as s:
                existing = get_resources(s, int(node_id))
                if existing:
                    return self._render_resources_md(existing)
        except Exception:
            return RESOURCE_EMPTY_MD

        import threading

        def _worker():
            try:
                with Session(engine) as s:
                    node = s.get(KnowledgeNode, int(node_id))
                    proj = (
                        s.get(LearningProject, int(project_id)) if project_id else None
                    )
                    if not node:
                        return
                    topic = proj.topic if proj else ""
                    items = generate_resources(node, topic)
                    save_resources_to_db(s, int(node_id), int(project_id), items)
            except Exception as e:
                logger.warning(f"自动拉取参考资料失败 (node {node_id}): {e}")

        threading.Thread(
            target=_worker,
            daemon=True,
            name=f"le-resources-{node_id}",
        ).start()
        return "⏳ 正在自动拉取参考资料，稍后刷新本节即可查看。"

    def _gen_resources(self, node_id, project_id):
        """生成参考资料 (普通函数, 接受同步等待)。"""
        if not node_id:
            return "*请先选择知识点*", "⚠️ 请先选择知识点"
        try:
            with Session(engine) as s:
                node = s.get(KnowledgeNode, int(node_id))
                proj = s.get(LearningProject, int(project_id)) if project_id else None
                topic = proj.topic if proj else ""
                items = generate_resources(node, topic)
                saved = save_resources_to_db(s, int(node_id), int(project_id), items)
                res_md = self._render_resources_md(saved)
            pulled = len(saved)
            if pulled == 0:
                return res_md, "⚠️ 未拉取到可展示参考资料"
            return res_md, f"✅ 已拉取 {pulled} 份参考资料"
        except Exception as e:
            return f"*生成失败: {e}*", f"❌ {e}"

    def _preview_resource(self, url):
        if not url or not url.strip():
            return "*请输入 URL*"
        return fetch_preview(url.strip())

    # ---- 划词解释 ----
    def _on_term_selected(self, term, node_id=None):
        if not term or not term.strip():
            return ""
        return self._do_explain(term.strip(), node_id)

    def _on_term_selected_manual(self, term, node_id):
        if not term or not term.strip():
            return "⚠️ 请先选中一个词, 或在此输入要解释的词"
        return self._do_explain(term.strip(), node_id)

    def _do_explain(self, term, node_id=None):
        try:
            with Session(engine) as s:
                nid = int(node_id) if node_id else None
                node = s.get(KnowledgeNode, nid) if nid else None
                proj = s.get(LearningProject, node.project_id) if node else None
                topic = proj.topic if proj else ""
            if not node:
                return f"**{term}**: 请先选择一个知识点, 以获得基于上下文的解释。"
            result = explain_term(term, node, topic)
            return f"### 🔍 {term}\n\n{result}"
        except Exception as e:
            return f"❌ 解释失败: {e}"

    # ---- AI 对话 (generator: 先显示用户消息, 再流式回复) ----
    def _chat_send(self, message, node_id, history, chat_mode="chat", show_chain=False, user_id="default"):
        if not message or not message.strip():
            yield history, "", history, "", gr.update(visible=False), ""
            return

        user_msg = message.strip()
        new_history = (history or []) + [{"role": "user", "content": user_msg}]
        yield new_history, "", new_history, "", gr.update(visible=False), ""

        mem_hint = ""
        try:
            from learning_ext.llm import chat

            with Session(engine) as s:
                node = s.get(KnowledgeNode, int(node_id)) if node_id else None
                proj = s.get(LearningProject, node.project_id) if node else None

            if chat_mode == "multiagent" and node is not None:
                # 多 Agent 协作模式
                try:
                    from learning_ext.multiagent.orchestrator import multi_agent_chat

                    result = multi_agent_chat(
                        user_msg, node, proj.topic if proj else "",
                    )
                    chain = result.get("chain", [])
                    final_reply = result.get("final", "")

                    # 在对话中插入中间 agent 输出（仅 show_chain=True 时）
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
                    elif chain:
                        # 不显示思考过程，只显示最终回复
                        reply = final_reply
                    else:
                        reply = final_reply
                except Exception as e:
                    logger.warning(f"MultiAgent 失败，降级为普通对话: {e}")
                    reply = self._single_agent_reply(s, node, proj, user_msg, mem_ctx="", uid=user_id)
            elif chat_mode == "feynman" and node is not None:
                # 费曼对话模式：AI 扮小白，引导用户讲解
                try:
                    from learning_ext.feynman.service import feynman_chat

                    reply = feynman_chat(
                        node_title=node.title,
                        node_description=(node.description or "")[:500],
                        user_message=user_msg,
                        history=history,
                    )
                    # 显示结束按钮和提示
                    final_history = new_history + [{"role": "assistant", "content": reply}]
                    yield final_history, "", final_history, "", gr.update(visible=True), "💡 解释完知识点后，点击「结束费曼」让 AI 总结你的薄弱点。"
                    return
                except Exception as e:
                    logger.warning(f"费曼对话失败: {e}")
                    reply = f"❌ 费曼对话失败: {e}"
            elif chat_mode == "socrates" and node is not None:
                # 苏格拉底模式：启发式提问，不给答案
                try:
                    from learning_ext.feynman.service import socrates_chat

                    reply = socrates_chat(
                        node_title=node.title,
                        node_description=(node.description or "")[:500],
                        user_message=user_msg,
                        history=history,
                    )
                except Exception as e:
                    logger.warning(f"苏格拉底对话失败: {e}")
                    reply = f"❌ 苏格拉底对话失败: {e}"
            else:
                # 普通答疑模式
                try:
                    from learning_ext.memory.service import MemoryService
                    from learning_ext.memory.provider import SQLiteMemoryProvider

                    svc = MemoryService(SQLiteMemoryProvider(engine))
                    mem_ctx = svc.build_context_for_chat(
                        user_id, node_title=node.title if node else "",
                        node_description=(node.description or "")[:500] if node else "",
                    )
                    # 统计记忆条数用于显示提示
                    if mem_ctx:
                        lines = [l for l in mem_ctx.split("\n") if l.startswith("- [")]
                        if lines:
                            mem_hint = f"🧠 已加载 {len(lines)} 条学习记忆"
                except Exception:
                    mem_ctx = ""
                reply = self._single_agent_reply(s, node, proj, user_msg, mem_ctx, uid=user_id)

            final_history = new_history + [{"role": "assistant", "content": reply}]
            yield final_history, mem_hint, final_history, "", gr.update(visible=False), ""

            # 后台持久化对话（不阻塞 UI）
            self._persist_chat(node_id, user_msg, reply, user_id=user_id, mode=chat_mode)

            # 后台持久化对话（不阻塞 UI）
            self._persist_chat(node_id, user_msg, reply, user_id=user_id, mode=chat_mode)

            # 后台分析对话提取记忆（不阻塞 UI）
            self._extract_memories_bg(node_id, user_msg, reply, history, user_id=user_id)

        except Exception as e:
            logger.exception("_chat_send 失败")
            err = new_history + [{"role": "assistant", "content": f"❌ 出错了: {e}"}]
            yield err, mem_hint, err, "", gr.update(visible=False), ""

    @staticmethod
    def _single_agent_reply(session, node, proj, user_msg, mem_ctx, uid="default"):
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

    def _persist_chat(self, node_id, user_msg, reply, user_id="default", mode="chat"):
        """后台线程持久化对话到 DB。"""
        import threading

        nid = int(node_id) if node_id else None

        def _worker():
            try:
                from learning_ext.memory.conversation import ConversationService

                svc = ConversationService(engine)
                pid = None
                try:
                    with Session(engine) as s:
                        proj = s.exec(
                            select(LearningProject).order_by(
                                LearningProject.id.desc()
                            ).limit(1)
                        ).first()
                        if proj:
                            pid = proj.id
                except Exception:
                    pass

                # 恢复或创建 session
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

    def _extract_memories_bg(self, node_id, user_msg, reply, history, user_id="default"):
        """后台线程分析对话，提取记忆。"""
        import threading
        import time

        nid = int(node_id) if node_id else None

        def _worker():
            # 延迟 30s 执行，避免和持久化竞争
            time.sleep(30)
            try:
                from learning_ext.memory.service import MemoryService
                from learning_ext.memory.provider import SQLiteMemoryProvider

                svc = MemoryService(SQLiteMemoryProvider(engine))
                # 用最近 2-3 轮对话提取
                recent = (history or [])[-6:] + [
                    {"role": "user", "content": user_msg},
                    {"role": "assistant", "content": reply},
                ]
                # 尝试从 error_pattern 中提取用户暴露的理解盲区
                query = f"{user_msg} {reply}"
                mems = svc.search(user_id, query, limit=3)
                # 如果找到相关 error_pattern，说明用户在问同类问题
                # 这里可以扩展为调用 extractor，但先留作手动触发的入口
            except Exception:
                logger.warning("[memory] 对话记忆提取失败", exc_info=True)

        threading.Thread(target=_worker, daemon=True, name=f"le-extract-{nid or 'unknown'}").start()

    def _append_last_assistant_to_node(self, node_id, history):
        if not node_id:
            return gr.update(), "⚠️ 请先选择知识点"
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
            return gr.update(), "⚠️ 还没有可并入正文的 AI 助教回答"
        supplement = self._build_ai_supplement_markdown(user_question, assistant_reply)
        try:
            with Session(engine) as s:
                node = s.get(KnowledgeNode, int(node_id))
                if not node:
                    return gr.update(), "⚠️ 知识点不存在"
                current = (node.description or "").rstrip()
                node.description = f"{current}\n\n{supplement}" if current else supplement
                s.add(node)
                s.commit()
                updated = node.description
            return updated, "✅ 已并入本节正文末尾，原内容未改动"
        except Exception as e:
            return gr.update(), f"❌ 并入失败: {e}"

    def _feynman_finish(self, node_id, project_id, history):
        """费曼对话结束，从对话历史中提取记忆。"""
        if not history:
            return "⚠️ 还没有对话记录"
        try:
            from learning_ext.memory.extractor import extract_from_feynman_finish
            from learning_ext.memory.service import MemoryService
            from learning_ext.memory.provider import SQLiteMemoryProvider

            svc = MemoryService(SQLiteMemoryProvider(engine))
            count = extract_from_feynman_finish(
                svc, "default", history,
                node_title=f"节点 #{node_id}" if node_id else "",
            )
            return f"✅ 已分析对话并提取 {count} 条学习记忆，下次出题/复习会更有针对性。"
        except Exception as e:
            logger.exception("费曼总结失败")
            return f"❌ 总结失败: {e}"

    @staticmethod
    def _build_ai_supplement_markdown(user_question: str, assistant_reply: str) -> str:
        lines = [
            "---",
            "",
            "## AI 助教补充",
        ]
        if user_question:
            lines.extend(["", f"> 学习者追问：{user_question}"])
        lines.extend(["", assistant_reply.strip()])
        return "\n".join(lines)

    # ---- 环境配置 (generator: 流式显示命令输出) ----
    def _preview_env(self, project_id):
        """预览环境清单，不执行。"""
        if not project_id:
            return "*请先选择项目*", "⚠️ 请先选择项目"
        try:
            pid = int(project_id)
            with Session(engine) as s:
                env_task = s.exec(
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

    def _auto_setup(self, project_id):
        if not project_id:
            yield gr.update(visible=False), "⚠️ 请先选择项目"
            return
        try:
            pid = int(project_id)
        except (ValueError, TypeError):
            yield gr.update(visible=False), "⚠️ ID无效"
            return
        with Session(engine) as s:
            proj = s.get(LearningProject, pid)
            env_task = s.exec(
                select(Task)
                .where(Task.project_id == pid)
                .where(Task.task_type == "env")
            ).first()
            if not proj or not env_task or not env_task.description:
                yield gr.update(visible=False), "⚠️ 无环境清单"
                return
            env_md = env_task.description
            bg = proj.background or ""

        from learning_ext.practice.auto_setup import (
            generate_install_commands,
            preview_commands,
            run_all_commands,
        )

        # ---- Step 1: dry-run 预览命令 ----
        try:
            commands = preview_commands(env_md, bg)
        except Exception as e:
            yield gr.update(visible=True, value=f"❌ {e}"), f"❌ {e}"
            return

        if not commands:
            yield gr.update(visible=True, value="✅ 无需配置"), "✅"
            return

        # 构建预览面板内容
        preview_lines = ["### 🔍 待执行命令预览（请确认后执行）\n"]
        for i, c in enumerate(commands, 1):
            cmd = c.get("cmd", "")
            desc = c.get("desc", "")
            danger = c.get("danger", "low")
            warn = c.get("_preview_warn", "")
            icon = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(danger, "🟢")
            preview_lines.append(f"\n**[{i}]** {icon} **{desc}**")
            preview_lines.append(f"   `cmd`: `{cmd}`")
            if warn:
                preview_lines.append(f"   > {warn}")

        preview_lines.append("\n---\n> 💡 确认上述命令后，点击下方「🤖 确认并执行」开始安装。")
        preview_md = "\n".join(preview_lines)

        yield gr.update(visible=True, value=preview_md), "👁 已生成命令预览，请确认后执行"

    def _confirm_and_setup(self, project_id):
        """用户确认后执行自动配置。"""
        if not project_id:
            yield gr.update(visible=False), "⚠️ 请先选择项目"
            return
        try:
            pid = int(project_id)
        except (ValueError, TypeError):
            yield gr.update(visible=False), "⚠️ ID无效"
            return
        with Session(engine) as s:
            proj = s.get(LearningProject, pid)
            env_task = s.exec(
                select(Task)
                .where(Task.project_id == pid)
                .where(Task.task_type == "env")
            ).first()
            if not proj or not env_task or not env_task.description:
                yield gr.update(visible=False), "⚠️ 无环境清单"
                return
            env_md = env_task.description
            bg = proj.background or ""

        from learning_ext.practice.auto_setup import (
            generate_install_commands,
            run_all_commands,
        )

        try:
            commands = generate_install_commands(env_md, bg)
        except Exception as e:
            yield gr.update(visible=True, value=f"❌ {e}"), f"❌ {e}"
            return

        if not commands:
            yield gr.update(visible=True, value="✅ 无需配置"), "✅"
            return

        log_lines = []
        for chunk in run_all_commands(commands):
            log_lines.append(chunk.rstrip("\n"))
            yield gr.update(visible=True, value="\n".join(log_lines)), "⏳ 执行中..."
        yield gr.update(visible=True, value="\n".join(log_lines)), "✅ 完成"

    def _apply_env(self, project_id):
        if not project_id:
            return "⚠️ 请先选择项目"
        try:
            with Session(engine) as s:
                t = s.exec(
                    select(Task)
                    .where(Task.project_id == int(project_id))
                    .where(Task.task_type == "env")
                ).first()
                if t:
                    t.status = "done"
                    s.add(t)
                    s.commit()
            return "✅ 环境已配置"
        except Exception as e:
            return f"❌ {e}"

    # ---- 重新生成 ----
    def _regen_current_node(self, node_id, project_id):
        """重新生成本节教学内容 (普通函数)。"""
        if not node_id:
            return "⚠️ 请先选择知识点", gr.update(), gr.update()
        try:
            nid = int(node_id)
            with Session(engine) as s:
                proj = s.get(LearningProject, int(project_id)) if project_id else None
                topic = proj.topic if proj else ""
            ok = generate_node_summary_to_db(nid, topic, force=True)
            if not ok:
                return "❌ 生成失败", gr.update(), gr.update()
            with Session(engine) as s:
                node = s.get(KnowledgeNode, nid)
                proj = s.get(LearningProject, node.project_id)
                header_html = self._build_node_header_html(node, proj)
                prereq_md = self._build_prereq_markdown(s, node)
                guide = node.description or ""
            return "✅ 已重新生成", header_html, prereq_md, guide
        except Exception as e:
            return f"❌ {e}", gr.update(), gr.update(), gr.update()

    def _audit_current_node(self, node_id):
        """审计当前教材是否完整全面。"""
        if not node_id:
            return "⚠️ 请先选择知识点"
        try:
            with Session(engine) as s:
                return audit_node_content(s, int(node_id))
        except Exception as e:
            return f"❌ 审计失败: {e}"

    def _regen_all(self, project_id, force=False):
        try:
            pid = int(project_id) if project_id else None
            result = regenerate_all_content(project_id=pid, force=force)
            scope = f"项目#{pid}" if pid else "所有项目"
            mode = "强制重生成" if force else "补全"
            return f"📦 **{mode}** {scope}: 排队{result['queued']}节, 跳过{result['skipped']}节。后台生成中。"
        except Exception as e:
            return f"❌ {e}"

    # ---- 状态 ----
    def _set_status(self, node_id, status):
        if not node_id:
            return (
                "⚠️ 请先选择知识点",
                gr.update(),
                gr.update(),
            )
        try:
            nid = int(node_id)
            with Session(engine) as s:
                node = set_node_status(s, nid, status)
                pid = node.project_id
                proj = s.get(LearningProject, pid)
                topic = proj.topic if proj else ""
                if status == STATUS_MASTERED:
                    pending = get_nodes_without_content(s, pid, limit=3)
                    pids = [n.id for n in pending if n.id != nid]
                    if pids:
                        generate_summaries_background(pid, topic, pids)
                prog = get_project_progress(s, pid)
                progress_md = self._build_progress_md(prog)
                nodes_data = self._build_nodes_data(s, pid)
            course_c = self._build_drop_choices(nodes_data)
            if status == STATUS_MASTERED:
                msg = "🎉 已掌握！下一节内容正在后台生成。"
            elif status == STATUS_LEARNING:
                msg = "📖 已标记学习中。"
            else:
                msg = "⏭ 已跳过。"
            return (
                msg,
                progress_md,
                gr.update(choices=course_c, value=str(nid)),
            )
        except Exception as e:
            return f"❌ {e}", gr.update(), gr.update()
