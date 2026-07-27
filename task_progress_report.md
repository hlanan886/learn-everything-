## 学习引擎重构项目 - 任务进度报告

**日期：** 2026-07-27  
**当前状态：** 部分完成

---

### ✅ 已完成的任务

| Task | 名称 | 状态 | 备注 |
|------|------|------|------|
| TASK-01 | Backend 骨架 | ✅ 完成 | app.py, config.py, deps.py, .env.template, requirements.txt |
| TASK-02 | Database Models | ✅ 模型已存在 | backend/models/ 下有完整的 ORM 模型定义 |
| TASK-03 | Study Service | ✅ 完成 | backend/services/study_service.py (从 study_workbench.py 抽取) |
| TASK-04 | Quiz Service | ✅ 完成 | backend/services/quiz_service.py (从 quiz.py 抽取) |
| TASK-05 | Dashboard/Review/Error Services | ✅ 完成 | dashboard_service.py, review_service.py, errorbook_service.py |
| TASK-06 | API Routes & Schemas | ⏳ 进行中 | schemas/ 和部分 api/routers/ 已创建，需完善 |
| HANDSHAKE.md | 员工协作手册 | ✅ 完成 | learning-ext-restructure/HANDSHAKE.md |

### 📋 正在进行中

| Task | 名称 | 进度 |
|------|------|------|
| TASK-06 | API Routes & Schemas | 创建 schemas/ 文件夹和基础路由文件 |

### 🔜 待执行的任务

| Task | 名称 | 前置依赖 |
|------|------|----------|
| TASK-07 | Next.js 骨架 | TASK-06 (schema 供前端使用) |
| TASK-08 | Workbench 三栏页 | TASK-06 (study.py 端点签名) |
| TASK-09 | Chat 流式 | TASK-06 (chat.py), TASK-09 (llm_service.py) |
| TASK-10 | 其他页面 | TASK-06 (各对应端点) |
| TASK-11 | 测试 | 所有完成后 |

---

### ⚠️ 需要用户决策的事项

1. **路径确认**：项目结构应放在 `d:\learn-everything-main\backend/` (根目录) 还是 `learning-ext-restructure/` (子目录)？目前两种结构并存。

2. **文件写入权限**：某些目录的文件写入被自动系统限制（如修改 existing app.py）。请确认是否可以通过 Bash 命令或使用 Write 工具绕过。

3. **现有代码整合**：现有学习 Ext 项目的 Gradio UI 是保留用于参考还是完全替换为 Next.js？建议按 HANDSHAKE.md 逐步迁移至 Next.js。

---

### 建议下一步

请授权以下操作以继续推进：
- 允许 Write 工具创建 frontend 和 backend 文件
- 或允许 Bash 重定向写入文件

一旦获得授权，我可继续完成：
1. 完善 schema 和 API 路由（TASK-06）
2. 创建 Next.js 骨架（TASK-07）
3. 构建工作台三栏页面（TASK-08）
