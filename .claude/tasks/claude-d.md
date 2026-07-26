# Claude-D 专属任务指令

## 你是 Claude-D — UX/前端体验专家

## 你的唯一任务：P0 — 「开始学习」按钮 + 新手引导

### 背景
- 产品优化报告发现：新用户打开软件后没有明确指引，保存路线后不知道下一步去哪
- 对标不背单词/Quizlet/Duolingo：3步内完成首次学习循环
- 需要增加即时正反馈和学习节奏感

### 你必须做什么（只做这些）

#### 第一部分：「开始学习」按钮（P0）

1. **在 `learning_ext/pages/path_generator.py` 修改 `_handle_save_with_setup`**
   - 当前第465-477行的 `final_md` 末尾只有文字引导
   - 在 Markdown 末尾加一个 Gradio Button 绑定
   - 按钮文案："🚀 开始学习"
   - 点击后自动切换到「学习工作台」Tab 并预加载第一个节点
   - 使用 Gradio 的 click 事件 + JS 实现 Tab 切换

2. **具体改动位置**
   - 在 `on_building_ui()` 中，`save_btn` 后面添加新按钮
   - 在 `on_register_events()` 中绑定新按钮的 click 事件
   - 新按钮 → 跳转到 learning-workbench-tab + 选中第一个课程

#### 第二部分：工作台「今日任务」面板（P0）

3. **在 `learning_ext/pages/study_workbench.py` 顶部加今日任务面板**
   - 位置：`on_building_ui()` 中 "# 📚 学习工作台" Markdown 之后
   - 显示三行数据：待学节点数 + 待复习卡片数 + 待做测验
   - 数据来源：`get_project_progress()`, `get_due_cards()`, quiz stats
   - 用 HTML 组件渲染（参考 app.py 已有的 CSS 变量）

#### 第三部分：新手引导模态框（P0）

4. **新增引导组件**
   - 首次进入时弹出 4 步引导：① 生成路线 → ② 保存项目 → ③ 工作台学习 → ④ 复习测验
   - 每步高亮对应区域，点击「下一步」自动跳转到对应 Tab
   - 类似 Notion AI 的 onboarding tour
   - 用 localStorage 记录是否已展示过（参考 `app.py:334-398` 的 `state_persist_js` 模式）

#### 第四部分：学习进度可视化增强（P0）

5. **修改进度显示**
   - 当前 `_build_progress_md()` 已有进度条 — 在此基础上增强
   - 增加"预估剩余时间"（基于已完成节点的速率推算）
   - 完成一节时加动画效果（CSS transition）

### 你只能改这些文件
- `learning_ext/pages/path_generator.py`（加跳转按钮）
- `learning_ext/pages/study_workbench.py`（加今日任务面板 + 新手引导 + 进度条增强）
- `learning_ext/app.py`（只读，参考 state_persist_js 的实现方式）
- `docs/product-audit-and-optimization-2026-07-24.md`（只读，参考优化方案 #1-#6）

### 你绝对不能碰的文件
- ❌ learning_ext/context.py（Claude-C在做）
- ❌ learning_ext/practice/auto_setup.py（Claude-B在做）
- ❌ learning_ext/daily_report/service.py（Claude-B在做）
- ❌ tests/*（Claude-A在做）
- ❌ learning_ext/app.py 的 Tab 注册逻辑（不改 ui() 方法）
- ❌ learning_ext/db/models.py（任何人不能改）
- ❌ 任何 service.py 的业务逻辑（只改 pages 层的 UI）

### 完成后必须做
1. 读 `.claude/TASK_BOARD.md`
2. 把 `- [ ] P0 UX: 开始学习按钮` 改为 `- [x]`
3. 在"已完成(今日)"追加一行：`- [x] ... | Claude-D | 完成: HH:MM`
4. 在"发现与决策记录"追加：`[Claude-D] 日期 - 你的发现`
5. **不要做任何其他事，等主控重新分配下一轮**

---
*分配者: 主控Claude | 时间: 2026-07-25 16:00*
