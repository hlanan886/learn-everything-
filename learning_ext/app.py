"""学习 Agent 的主 App。

继承 Kotaemon 的 App，在原 Tab 基础上插入学习特化 Tab：
    使用指南 | 模型配置 | 知识问答 | 学习路线 | 工作台 | 复习 | 测验 | 看板 | 错题本 | 资料库
"""

from __future__ import annotations

import logging

import gradio as gr
from decouple import config
from ktem.main import App as KotaemonApp
from theflow.settings import settings as flowsettings

logger = logging.getLogger(__name__)

# Gradio 4.x + Kotaemon 底座的 gradio_config JSON 超过 500KB，
# Edge/Chrome 解析时 Svelte 初始化失败导致白屏。
# 这个 JS 在 gradio-app 挂载超时（5秒）后显示友好提示。
_GRADIO_FALLBACK_JS = """
(function(){
  var started=false;
  function markStarted(){started=true;}
  setTimeout(function(){
    if(!started){
      var app=document.querySelector('gradio-app');
      if(app){
        var msg=document.createElement('div');
        msg.style.cssText='position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);'+
          'background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:32px;'+
          'max-width:480px;width:90%;box-shadow:0 8px 32px rgba(0,0,0,0.1);'+
          'font-family:-apple-system,BlinkMacSystemFont,sans-serif;z-index:9999;';
        msg.innerHTML='<h2 style="margin:0 0 12px;color:#4F46E5;">⏳ 正在加载...</h2>'+
          '<p style="color:#6B7280;margin:0 0 16px;font-size:14px;">页面内容较多，请等待几秒钟。</p>'+
          '<p style="color:#9CA3AF;margin:0;font-size:12px;">这是 Gradio 4.x 的已知限制（大 JSON 内联）。'+
          '如果长时间无响应，请按 F12 查看控制台错误。</p>';
        app.appendChild(msg);
      }
    }
  },5000);
})();
"""

KH_DEMO_MODE = getattr(flowsettings, "KH_DEMO_MODE", False)
KH_SSO_ENABLED = getattr(flowsettings, "KH_SSO_ENABLED", False)

# 大幅增强美化 CSS
BEAUTIFY_CSS = """
<style>
:root {
    --le-primary: #4F46E5;
    --le-primary-light: #818CF8;
    --le-primary-dark: #3730A3;
    --le-bg: #F3F4F6;
    --le-card: #FFFFFF;
    --le-border: #E5E7EB;
    --le-text: #111827;
    --le-text-muted: #6B7280;
    --le-success: #10B981;
    --le-warning: #F59E0B;
    --le-danger: #EF4444;
    --le-shadow: 0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04);
    --le-shadow-md: 0 4px 6px -1px rgba(0,0,0,0.08), 0 2px 4px -2px rgba(0,0,0,0.05);
    --le-radius: 12px;
}

/* ===== 全局字体 ===== */
html, body, .gradio-container, .gradio-container * {
    font-family: -apple-system, BlinkMacSystemFont, "Microsoft YaHei", "PingFang SC", "Hiragino Sans GB", "Segoe UI", Roboto, sans-serif !important;
}

/* ===== 主容器 ===== */
.gradio-container {
    max-width: 100% !important;
    padding: 0 !important;
    background: var(--le-bg) !important;
    min-height: 100vh;
}
footer {display:none !important;}

/* ===== Tab 导航条 (顶部) ===== */
#tabs > .tab-nav {
    background: var(--le-card) !important;
    border-bottom: 1px solid var(--le-border) !important;
    padding: 0 8px !important;
    position: sticky !important;
    top: 0 !important;
    z-index: 1000 !important;
    box-shadow: 0 2px 8px rgba(0,0,0,0.05) !important;
    display: flex !important;
    flex-wrap: nowrap !important;
    overflow-x: auto !important;
    scrollbar-width: thin;
}
#tabs > .tab-nav::-webkit-scrollbar {height: 4px;}
#tabs > .tab-nav::-webkit-scrollbar-thumb {background: #D1D5DB; border-radius:2px;}
#tabs > .tab-nav > button {
    font-size: 14px !important;
    font-weight: 600 !important;
    padding: 16px 16px !important;
    border: none !important;
    border-bottom: 3px solid transparent !important;
    border-radius: 0 !important;
    background: transparent !important;
    color: var(--le-text-muted) !important;
    transition: all 0.2s ease !important;
    white-space: nowrap !important;
    margin: 0 !important;
}
#tabs > .tab-nav > button:hover {
    color: var(--le-primary) !important;
    background: rgba(79,70,229,0.06) !important;
}
#tabs > .tab-nav > button.selected {
    color: var(--le-primary) !important;
    border-bottom-color: var(--le-primary) !important;
    background: transparent !important;
    font-weight: 700 !important;
}

/* ===== 内容区域 ===== */
.tabitem {
    padding: 24px 32px !important;
    max-width: 1400px;
    margin: 0 auto;
}

/* ===== 卡片/区块 ===== */
.gradio-container .form,
.gradio-container .gr-block,
.gradio-container .gr-box,
.gradio-container .gradio-accordion,
.gradio-container .gr-form,
.gradio-container .wrap:not(.tab-nav):not(.gap) {
    border-radius: var(--le-radius) !important;
    border: 1px solid var(--le-border) !important;
    background: var(--le-card) !important;
    box-shadow: var(--le-shadow) !important;
}
.gradio-container .gradio-accordion {
    overflow: hidden;
}

/* ===== 输入框 ===== */
.gradio-container input[type="text"],
.gradio-container input[type="password"],
.gradio-container input[type="number"],
.gradio-container textarea,
.gradio-container select {
    border-radius: 8px !important;
    border: 1px solid var(--le-border) !important;
    font-size: 14px !important;
    transition: all 0.2s !important;
}
.gradio-container input[type="text"]:focus,
.gradio-container input[type="password"]:focus,
.gradio-container textarea:focus,
.gradio-container select:focus {
    border-color: var(--le-primary-light) !important;
    box-shadow: 0 0 0 3px rgba(79,70,229,0.12) !important;
}

/* ===== 按钮 ===== */
.gradio-container button.primary,
.gradio-container button[data-testid="submit-button"] {
    background: linear-gradient(135deg, var(--le-primary) 0%, var(--le-primary-light) 100%) !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    color: white !important;
    padding: 10px 20px !important;
    box-shadow: 0 2px 8px rgba(79,70,229,0.25) !important;
    transition: all 0.2s !important;
    font-size: 14px !important;
}
.gradio-container button.primary:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 4px 14px rgba(79,70,229,0.35) !important;
}
.gradio-container button.primary:active {
    transform: translateY(0) !important;
}
/* stop/危险按钮 */
.gradio-container button[variant="stop"],
.gradio-container .stop {
    background: var(--le-danger) !important;
    color: white !important;
}
/* 次按钮 */
.gradio-container button:not(.primary):not([variant="stop"]):not(.tool):not(.icon-button) {
    border-radius: 8px !important;
    border: 1px solid var(--le-border) !important;
    background: var(--le-card) !important;
    color: var(--le-text) !important;
    font-weight: 500 !important;
    padding: 10px 20px !important;
    transition: all 0.2s !important;
    font-size: 14px !important;
}
.gradio-container button:not(.primary):not([variant="stop"]):not(.tool):not(.icon-button):hover {
    border-color: var(--le-primary-light) !important;
    color: var(--le-primary) !important;
    background: rgba(79,70,229,0.04) !important;
}

/* ===== Markdown 渲染 ===== */
.gradio-container .prose, .gradio-container .md {
    font-size: 14.5px !important;
    line-height: 1.7 !important;
    color: var(--le-text) !important;
    max-width: none !important;
}
.gradio-container h1 {
    color: var(--le-text) !important;
    font-weight: 700 !important;
    font-size: 26px !important;
    margin-top: 0 !important;
    padding-bottom: 10px !important;
    border-bottom: 2px solid var(--le-primary) !important;
}
.gradio-container h2 {
    color: var(--le-text) !important;
    font-weight: 700 !important;
    font-size: 20px !important;
    border-left: 4px solid var(--le-primary) !important;
    padding-left: 12px !important;
}
.gradio-container h3 {
    color: var(--le-text) !important;
    font-weight: 600 !important;
    font-size: 17px !important;
}
.gradio-container blockquote {
    background: #EEF2FF !important;
    border-left: 4px solid var(--le-primary) !important;
    padding: 12px 16px !important;
    border-radius: 0 8px 8px 0 !important;
    color: var(--le-text) !important;
    margin: 12px 0 !important;
}
.gradio-container blockquote p {margin: 0 !important;}
.gradio-container code {
    background: #F3F4F6 !important;
    color: var(--le-primary-dark) !important;
    padding: 2px 6px !important;
    border-radius: 4px !important;
    font-size: 13px !important;
    font-family: "JetBrains Mono", Consolas, Monaco, monospace !important;
}
.gradio-container pre {
    border-radius: 8px !important;
    border: 1px solid var(--le-border) !important;
}
.gradio-container ul, .gradio-container ol {padding-left: 24px !important;}
.gradio-container li {margin: 4px 0 !important;}

/* ===== 表格/Dataframe ===== */
.gradio-container table, .gradio-container .gradio-dataframe {
    border-radius: 8px !important;
    overflow: hidden !important;
}
.gradio-container table thead {
    background: var(--le-primary) !important;
    color: white !important;
}
.gradio-container table th {
    color: white !important;
    font-weight: 600 !important;
}
.gradio-container table tr:nth-child(even) {
    background: #F9FAFB !important;
}

/* ===== 指标卡片 ===== */
.le-metric {
    display: inline-block;
    background: var(--le-card);
    border: 1px solid var(--le-border);
    border-radius: var(--le-radius);
    padding: 20px 28px;
    margin: 6px;
    text-align: center;
    box-shadow: var(--le-shadow);
    min-width: 120px;
}
.le-metric .val {
    font-size: 32px;
    font-weight: 800;
    color: var(--le-primary);
    display: block;
    line-height: 1.2;
}
.le-metric .lbl {
    font-size: 13px;
    color: var(--le-text-muted);
    margin-top: 6px;
}

/* ===== 标签页内的滚动 ===== */
.scrollable {max-height: calc(100vh - 70px) !important; overflow-y: auto !important;}

/* ===== 滚动条 ===== */
.gradio-container ::-webkit-scrollbar {width: 8px; height: 8px;}
.gradio-container ::-webkit-scrollbar-track {background: transparent;}
.gradio-container ::-webkit-scrollbar-thumb {background: #D1D5DB; border-radius: 4px;}
.gradio-container ::-webkit-scrollbar-thumb:hover {background: #9CA3AF;}

/* ===== 隐藏一些 Kotaemon 默认丑陋元素 ===== */
.gradio-container .tooltip {display: none !important;}

/* ===== 状态提示美化 ===== */
.gradio-container .prose p:first-child:empty {display: none;}

/* ===== 项目卡片样式 ===== */
.le-project-card {
    background: var(--le-card) !important;
    border: 1px solid var(--le-border) !important;
    border-radius: 8px !important;
    padding: 12px 16px !important;
    margin: 8px 0 !important;
    box-shadow: var(--le-shadow) !important;
}
</style>
"""


class LearningApp(KotaemonApp):

    """带学习特化功能的 Kotaemon App"""

    public_events = ["onSignIn", "onSignOut"]

    def __init__(self):
        super().__init__()
        try:
            from learning_ext.bootstrap import init_learning_ext

            init_learning_ext()
        except Exception as e:
            logger.warning(f"learning_ext 初始化延迟: {e} (将在首次使用时重试)")

    def _inject_css(self):
        try:
            gr.HTML(BEAUTIFY_CSS)
        except Exception:
            pass

    def make(self):
        markmap_js = """
        <script>
            window.markmap = {
                /** @type AutoLoaderOptions */
                autoLoader: {
                    toolbar: true, // Enable toolbar
                },
            };
        </script>
        """
        # Tab + 各页状态持久化：刷新后恢复当前 tab 及其内部状态
        state_persist_js = r"""
(function(){
var STORAGE_KEY='le_state';
function loadState(){try{var raw=localStorage.getItem(STORAGE_KEY);return raw?JSON.parse(raw):{}}catch(e){return{}}}
function saveState(data){try{var s=loadState();Object.assign(s,data);localStorage.setItem(STORAGE_KEY,JSON.stringify(s))}catch(e){}}

// === 辅助：安全地给 Gradio 组件赋值并触发 change 事件 ===
function setGradioValue(elemId, value){
  try{
    var el=document.getElementById(elemId);
    if(!el)return;
    // Gradio Dropdown/Slider 等组件通常把值存在 hidden input 或 data-value 属性上
    var hidden=el.querySelector('input[type="hidden"], [data-testid*="i0"]');
    if(hidden){hidden.value=value;hidden.dispatchEvent(new Event('change',{bubbles:true}))}
    else{
      //  fallback: 尝试找到可见的输入元素
      var inp=el.querySelector('input:not([type="hidden"]), select, textarea');
      if(inp){inp.value=value;inp.dispatchEvent(new Event('input',{bubbles:true}));inp.dispatchEvent(new Event('change',{bubbles:true}))}
    }
  }catch(e){}
}

// === 新手引导模态框（首次访问时弹出） ===
(function(){
  var ONBOARDING_KEY = 'le_onboarding_done';
  if(localStorage.getItem(ONBOARDING_KEY)) return;

  var overlay = document.createElement('div');
  overlay.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.5);z-index:9999;display:flex;align-items:center;justify-content:center;';
  overlay.innerHTML = '<div style="background:#fff;border-radius:16px;padding:32px;max-width:500px;width:90%;box-shadow:0 8px 32px rgba(0,0,0,0.2);text-align:center;">' +
    '<h2 style="margin:0 0 8px;color:#4F46E5;">🎓 欢迎使用学习 Agent！</h2>' +
    '<p style="color:#6B7280;margin:0 0 20px;">只需 4 步，开启你的学习之旅</p>' +
    '<div style="text-align:left;margin-bottom:20px;">' +
    '<p><strong>① ⚡ 配置 AI 模型</strong> — 填入 API Key（首次必做）</p>' +
    '<p><strong>② 🎯 生成学习路线</strong> — 输入选题，AI 自动拆解知识点</p>' +
    '<p><strong>③ 📚 开始学习</strong> — 在工作台逐个推进，标记掌握度</p>' +
    '<p><strong>④ 🔄 复习 + 测验</strong> — FSRS 间隔重复 + AI 出题查漏补缺</p>' +
    '</div>' +
    '<button onclick="this.parentElement.parentElement.remove();localStorage.setItem(\'' + ONBOARDING_KEY + '\',\'1\');" style="background:linear-gradient(135deg,#4F46E5,#818CF8);color:white;border:none;padding:12px 32px;border-radius:8px;font-size:16px;font-weight:600;cursor:pointer;">🚀 开始学习！</button>' +
    '</div>';
  document.body.appendChild(overlay);
  overlay.addEventListener('click', function(e){ if(e.target===overlay) overlay.remove(); });
})();

// === 页面加载时恢复 tab ===
window.addEventListener('DOMContentLoaded',function(){
  var s=loadState();
  if(!s.tabId)return;
  setTimeout(function(){
    try{
      // Gradio tabs 可能在 gradio-app 内部
      var btns=document.querySelectorAll('#tabs > .tab-nav > button, gradio-app #tabs > .tab-nav > button');
      btns.forEach(function(b){if(b.getAttribute('id')===s.tabId){b.click()}})
    }catch(e){}
  },300);

  // === 恢复各 tab 内部状态（等 Gradio 完全渲染）===
  setTimeout(function(){
    try{
      // 看板 - 项目选择
      if(s.dashboard&&s.dashboard.project_id) setGradioValue('le-dashboard-project-id', s.dashboard.project_id);
      // 复习页 - 项目选择
      if(s.review&&s.review.project_id) setGradioValue('le-review-project-id', s.review.project_id);
      // 测验页 - 项目选择、题目数、题型
      if(s.quiz){
        if(s.quiz.project_id) setGradioValue('le-quiz-project-id', s.quiz.project_id);
        if(s.quiz.count!==undefined) setGradioValue('le-quiz-count', s.quiz.count);
        if(s.quiz.qtype) setGradioValue('le-quiz-qtype', s.quiz.qtype);
      }
      // 错题本 - 项目选择
      if(s.errorbook&&s.errorbook.project_id) setGradioValue('le-errorbook-project-id', s.errorbook.project_id);
      // 工作台 - 项目选择、课程选择
      if(s.workbench){
        if(s.workbench.project_id) setGradioValue('le-workbench-project-id', s.workbench.project_id);
        if(s.workbench.course) setGradioValue('le-workbench-course-id', s.workbench.course);
      }
    }catch(e){}
  },1000);

  // === 监听 tab 切换并保存 ===
  var tabsEl=document.getElementById('tabs');
  if(tabsEl){
    new MutationObserver(function(){
      var nav=tabsEl.querySelector('.tab-nav');
      if(nav&&!tabsEl._le_bound){
        tabsEl._le_bound=true;
        nav.addEventListener('click',function(e){
          var b=e.target.closest('button');
          if(b)saveState({tabId:b.getAttribute('id')})
        },true);
      }
    }).observe(tabsEl,{childList:true,subtree:true});
  }
});
})();
"""
        external_js = (
            "<script src='https://cdnjs.cloudflare.com/ajax/libs/tributejs/5.1.3/tribute.min.js'>"
            f"{markmap_js}"
            "<script src='https://cdn.jsdelivr.net/npm/markmap-autoloader@0.16'></script>"
            "<script src='https://cdn.jsdelivr.net/npm/minisearch@7.1.1/dist/umd/index.min.js'></script>"
            "</script>"
            "<link rel='stylesheet' href='https://cdnjs.cloudflare.com/ajax/libs/tributejs/5.1.3/tribute.css'/>"
            f"<script>{state_persist_js}</script>"
        )

        with gr.Blocks(
            theme=self._theme,
            css=self._css,
            title=self.app_name,
            analytics_enabled=False,
            js=_GRADIO_FALLBACK_JS + self._js,
            head=external_js,
        ) as demo:
            self.app = demo
            # 不渲染 settings_state — 它的值（index.options + reasoning.options 大字典）
            # 被 Gradio 4.x 序列化到 HTML 中导致 500KB+ JSON，浏览器解析卡死白屏。
            # Kotaemon 底座的设置功能通过其他方式工作，不需要 gr.State 渲染。
            # self.settings_state.render()  # 已注释：避免 gradio_config 膨胀
            self.user_id.render()

            self.ui()

            self.declare_public_events()
            self.subscribe_public_events()
            self.register_events()
            self.on_app_created()

            demo.load(None, None, None, js=self._pdf_view_js)

        return demo

    def _build_quick_setup_tab(self, visible: bool):
        """极简模型配置页 (替换 Kotaemon 复杂的 Resources 页)"""
        from learning_ext.pages import QuickSetupPage

        with gr.Tab(
            "⚡ 模型配置",
            elem_id="quick-setup-tab",
            id="quick-setup-tab",
            visible=visible,
            elem_classes=["fill-main-area-height", "scrollable"],
        ) as self._tabs["quick-setup-tab"]:
            self.quick_setup_page = QuickSetupPage(self)
            self.quick_setup_page.on_building_ui()

    def _build_learning_tabs(self, visible: bool):
        from ktem.pages.chat import ChatPage
        from learning_ext.pages import (
            DashboardPage,
            ErrorBookPage,
            PathGeneratorPage,
            QuizPage,
            ReviewPage,
            StudyWorkbenchPage,
        )

        with gr.Tab(
            "🎯 学习路线",
            elem_id="learning-path-tab",
            id="learning-path-tab",
            visible=visible,
            elem_classes=["fill-main-area-height", "scrollable"],
        ) as self._tabs["learning-path-tab"]:
            self.learning_path_page = PathGeneratorPage(self)
            self.learning_path_page.on_building_ui()

        with gr.Tab(
            "📚 学习工作台",
            elem_id="learning-workbench-tab",
            id="learning-workbench-tab",
            visible=visible,
            elem_classes=["fill-main-area-height", "scrollable"],
        ) as self._tabs["learning-workbench-tab"]:
            self.learning_workbench_page = StudyWorkbenchPage(self)
            self.learning_workbench_page.on_building_ui()

        with gr.Tab(
            "💬 知识问答",
            elem_id="chat-tab",
            id="chat-tab",
            visible=visible,
            elem_classes=["fill-main-area-height", "scrollable"],
        ) as self._tabs["chat-tab"]:
            self.chat_page = ChatPage(self)

        with gr.Tab(
            "🔄 间隔复习",
            elem_id="learning-review-tab",
            id="learning-review-tab",
            visible=visible,
            elem_classes=["fill-main-area-height", "scrollable"],
        ) as self._tabs["learning-review-tab"]:
            self.learning_review_page = ReviewPage(self)
            self.learning_review_page.on_building_ui()

        with gr.Tab(
            "📝 查漏测验",
            elem_id="learning-quiz-tab",
            id="learning-quiz-tab",
            visible=visible,
            elem_classes=["fill-main-area-height", "scrollable"],
        ) as self._tabs["learning-quiz-tab"]:
            self.learning_quiz_page = QuizPage(self)
            self.learning_quiz_page.on_building_ui()

        with gr.Tab(
            "📊 学习看板",
            elem_id="learning-dashboard-tab",
            id="learning-dashboard-tab",
            visible=visible,
            elem_classes=["fill-main-area-height", "scrollable"],
        ) as self._tabs["learning-dashboard-tab"]:
            self.learning_dashboard_page = DashboardPage(self)
            self.learning_dashboard_page.on_building_ui()

        with gr.Tab(
            "❌ 错题本",
            elem_id="learning-errorbook-tab",
            id="learning-errorbook-tab",
            visible=visible,
            elem_classes=["fill-main-area-height", "scrollable"],
        ) as self._tabs["learning-errorbook-tab"]:
            self.error_book_page = ErrorBookPage(self)
            self.error_book_page.on_building_ui()

    def _build_guide_tab(self, visible: bool):
        from learning_ext.guide import build_guide_markdown

        with gr.Tab(
            "📖 使用指南",
            elem_id="learning-guide-tab",
            id="learning-guide-tab",
            visible=visible,
            elem_classes=["fill-main-area-height", "scrollable"],
            render=True,  # 首页始终渲染，其他 Tab 懒加载
        ) as self._tabs["learning-guide-tab"]:
            # 尝试从 app 获取用户名
            uid = getattr(getattr(self, "user_id", None), "value", "default") or "default"
            gr.Markdown(build_guide_markdown(username=uid))

    def _register_extra_events(self):
        for page_attr in (
            "quick_setup_page",
            "learning_path_page",
            "learning_workbench_page",
            "learning_review_page",
            "learning_quiz_page",
            "learning_dashboard_page",
            "error_book_page",
        ):
            page = getattr(self, page_attr, None)
            if page is not None and hasattr(page, "on_register_events"):
                try:
                    page.on_register_events()
                except Exception as e:
                    logger.warning(f"{page_attr} 事件绑定失败: {e}")

    def ui(self):
        """重写 UI：精简 Tab 为中文 + 极简配置页替换复杂 Resources 页"""
        from ktem.pages.setup import SetupPage
        from ktem.pages.chat import ChatPage

        KH_ENABLE_FIRST_SETUP_local = getattr(
            flowsettings, "KH_ENABLE_FIRST_SETUP", False
        )
        KH_APP_DATA_EXISTS_local = getattr(flowsettings, "KH_APP_DATA_EXISTS", True)
        if config("KH_FIRST_SETUP", default=False, cast=bool):
            KH_APP_DATA_EXISTS_local = False

        self._tabs = {}

        with gr.Tabs(render=False) as self.tabs:
            self._inject_css()

            vis = True

            # 1. 使用指南 (最先)
            self._build_guide_tab(visible=vis)
            # 2. 极简模型配置 (首次必配)
            self._build_quick_setup_tab(visible=vis)
            # 3-9. 学习特化功能 (路线/工作台/问答/复习/测验/看板/错题本)
            self._build_learning_tabs(visible=vis)
            # 11. 资料库 (最后管理资料)
            if len(self.index_manager.indices) == 1:
                for index in self.index_manager.indices:
                    with gr.Tab(
                        "📁 资料库",
                        elem_id="indices-tab",
                        elem_classes=[
                            "fill-main-area-height",
                            "scrollable",
                            "indices-tab",
                        ],
                        id="indices-tab",
                        visible=vis and not KH_DEMO_MODE,
                    ) as self._tabs[f"{index.id}-tab"]:
                        setattr(self, f"_index_{index.id}", index.get_index_page_ui())
            elif len(self.index_manager.indices) > 1:
                with gr.Tab(
                    "📁 资料库",
                    elem_id="indices-tab",
                    elem_classes=["fill-main-area-height", "scrollable", "indices-tab"],
                    id="indices-tab",
                    visible=vis and not KH_DEMO_MODE,
                ) as self._tabs["indices-tab"]:
                    for index in self.index_manager.indices:
                        with gr.Tab(
                            index.name, elem_id=f"{index.id}-tab"
                        ) as self._tabs[f"{index.id}-tab"]:
                            setattr(
                                self, f"_index_{index.id}", index.get_index_page_ui()
                            )

            if KH_ENABLE_FIRST_SETUP_local:
                with gr.Column(visible=False) as self.setup_page_wrapper:
                    self.setup_page = SetupPage(self)

    def on_subscribe_public_events(self):
        super().on_subscribe_public_events()

    def on_register_events(self):
        super().on_register_events()
