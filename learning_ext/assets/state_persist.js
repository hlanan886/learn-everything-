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
      // fallback: 尝试找到可见的输入元素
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
    '<button onclick="this.parentElement.parentElement.remove();localStorage.setItem(\'le_onboarding_done\',\'1\');" style="background:linear-gradient(135deg,#4F46E5,#818CF8);color:white;border:none;padding:12px 32px;border-radius:8px;font-size:16px;font-weight:600;cursor:pointer;">🚀 开始学习！</button>' +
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
      // 复习与测验页 - 共享项目选择 + 各自独立状态
      if(s.review_quiz){
        if(s.review_quiz.project_id) setGradioValue('le-review-quiz-project-id', s.review_quiz.project_id);
      }
      if(s.review&&s.review.project_id) setGradioValue('le-review-quiz-project-id', s.review.project_id);
      if(s.quiz){
        if(s.quiz.project_id) setGradioValue('le-review-quiz-project-id', s.quiz.project_id);
        if(s.quiz.count!==undefined) setGradioValue('le-quiz-count', s.quiz.count);
        if(s.quiz.qtype) setGradioValue('le-quiz-qtype', s.quiz.qtype);
      }
      if(s.errorbook&&s.errorbook.project_id) setGradioValue('le-review-quiz-project-id', s.errorbook.project_id);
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