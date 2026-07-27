# 学习 Agent (Learn Everything)

> **提示**：当前采用 **FastAPI + Next.js** 渐进式重构中，Gradio/Kotaemon 作为备用调试入口保留。

给任意选题，AI 制定学习路线 + 辅助搭建系统环境 + 给出实操；带知识库、文献管理、学习进度跟踪、艾宾浩斯记忆曲线复习、查漏补缺测验。**Windows 桌面应用，双击 exe 即用。**

---

## 🚀 快速开始

### 首次使用（开发者/高级用户）

1. **初始化环境**（需联网，约 5-15 分钟）：双击 `setup.bat`
2. **配置 LLM**：编辑 `kotaemon\.env`，填入任一 API key（DeepSeek 推荐）
3. **启动后端**：`cd backend && uvicorn app:app --reload --port 8000` （或运行 `start_backend.py`）
4. **启动前端**：`cd frontend && npm run dev` （Next.js App Router，默认 3000 端口）
5. **桌面启动**：双击 `launcher.py` — 自动打开 PyWebView 窗口，内嵌 Next.js 界面

### 打包成 exe 分发

1. `build_exe.bat` — PyInstaller 打包 launcher 为 `LearnEverything.exe`
2. `pack_portable.bat` — 组装完整便携版（含运行时，解压即用）

---

## 🏗️ 系统架构（FastAPI + Next.js）

```
┌──────────────────────────────────────────────────────────┐
│                   LearnEverything.exe (PyWebView)         │
│              (桌面窗口 shell, 加载 http://3000)           │
└──────────────┬───────────────────────────────────────────┘
               ▼
┌──────────────────────────────────────────────────────────┐
│                  Frontend (Next.js 14)                    │
│  React 18 + TypeScript + Tailwind CSS                     │
│  API 调用 → http://localhost:8000/api/                    │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐         │
│  │ 路由        │ │ 状态管理    │ │ 组件库      │         │
│  │ App Router  │ │ React Query │ │ Shadcn/UI   │         │
│  └─────────────┘ └─────────────┘ └─────────────┘         │
└──────────────┬───────────────────────────────────────────┘
               ▼ (HTTP/REST + SSE)
┌──────────────────────────────────────────────────────────┐
│                  Backend (FastAPI)                        │
│  Python 3.11 + Uvicorn + SQLAlchemy 2.0 + SQLModel        │
│                                                            │
│  ├─────────────────────────────────────────────────────┐   │
│  │ API Routers (业务端点)                              │   │
│  │ ├── projects.py                                    │   │
│  │ ├── nodes.py                                       │   │
│  │ ├── study.py (workbench, roadmap)                  │   │
│  │ ├── quiz.py                                        │   │
│  │ ├── memories.py (FSRS review)                      │   │
│  │ └── chat.py (SSE streaming)                        │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                            │
│  ├─────────────────────────────────────────────────────┐   │
│  │ Services (业务逻辑适配层)                           │   │
│  │ ├── study_service.py  ← 包装 learning_ext.path_..    │   │
│  │ ├── quiz_service.py   ← 包装 learning_ext.quiz       │   │
│  │ ├── fsrs_service.py   ← 包装 learning_ext.fsrs..     │   │
│  │ └── llm_service.py    ← LLM 调用封装               │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                            │
│  ├─────────────────────────────────────────────────────┐   │
│  │ Models (数据层)                                     │   │
│  │ └── 继承自 learning_ext/db/models，与 Kotaemon 共用  │   │
│  │     SQLite 数据库                                   │   │
│  └─────────────────────────────────────────────────────┘   │
└──────────────┬───────────────────────────────────────────┘
               ▼ (共享数据库)
┌──────────────────────────────────────────────────────────┐
│                 Data Layer (SQLite)                       │
│  - 复用 Kotaemon 的 user_data/sql.db                     │
│  - 学习特化表前缀 le_* (le_project, le_knode, le_card..) │
└──────────────────────────────────────────────────────────┘

[旁路] Gradio/Kotaemon (备用调试入口)
  - custom_app.py + launcher.py 保持运行 (7860 端口)
  - 功能等价但已停止维护，迁移完成后移除
```

---

## ⚙️ 开发模式对照表

| 模块 | Gradio (旧) | FastAPI+Next.js (新) | 状态 |
|------|-------------|---------------------|------|
| 后端框架 | Gradio 4.x (Blocks) | FastAPI + Uvicorn | ✅ 新为主 |
| 前端框架 | Gradio Blocks + JS | Next.js 14 + React 18 | ✅ 新为主 |
| 启动脚本 | `run.bat` / `launcher.py` | `backend/start_backend.py` + `npm run dev` | ✅ 双轨并行 |
| 页面 Tab | `learning_ext/pages/*.py` | `frontend/app/[page]/page.tsx` | 逐步迁移中 |
| 业务逻辑 | `learning_ext/*.py` | `backend/services/*.py` (包装后) | 服务层适配中 |
| 数据库 | `kotaemon/user_data/sql.db` | 同上（共享）| ✅ 一致 |
| LLM | `ktem.llms.manager.llms` | `backend/services/llm_service.py` | 适配中 |

---

## 📁 核心文件速查

### Backend (`backend/`)

| 文件 | 说明 |
|------|------|
| `app.py` | FastAPI 应用入口，注册 CORS 和所有 router |
| `config.py` | 配置项（数据库 URL、CORS 源、LLM 端点等） |
| `deps.py` | DB session 依赖注入 |
| `models/` | SQLAlchemy/SQLModel 数据模型（与 `learning_ext/db/models` 同步）|
| `services/` | 业务逻辑适配层——包装 `learning_ext/` 函数供 API 调用 |
| `api/routers/` | REST 端点（projects/nodes/study/quiz/memories/chat）|
| `schemas/` | Pydantic 请求/响应模型 |

### Frontend (`frontend/`)

| 目录 | 说明 |
|------|------|
| `app/` | Next.js App Router 页面路由 |
| `lib/` | API 工具函数（Axios 实例、错误处理）|
| `components/` | UI 组件（复用的 Card/Tab/Button 等）|
| `store/` | React Query 状态缓存 |

### Learning Extension (`learning_ext/`)

**原始业务代码（后端迁移的双写源）**：

| 目录 | 说明 |
|------|------|
| `pages/` | Gradio Tab 页面（StudyWorkbenchPage、QuizPage 等）— 仅调试用 |
| `path_generator/` → 路线生成 |
| `fsrs_review/` → FSRS 间隔重复 |
| `quiz/` → 出题与批改 |
| `progress/` → 学习进度与掌握度 |
| `memory/` → 对话历史与记忆提取 |
| `feynman/` → 费曼/苏格拉底对话 |
| `practice/` → 实操课程与环境配置 |
| `exporter/` → Anki/Markdown 导出 |

---

## 🩺 迁移进展（截至 2026-07）

已完成适配器实现的 Service：

- [x] `study_service.py` — 路由图生成、审计重写、工作台状态加载
- [x] `quiz_service.py` — 出题、批改、答题记录、错题分析
- [x] `fsns_service.py` — FSRS 间隔重复（get_due_cards, review_card, generate_cards_from_node...）
- [x] `chat_service.py` — 多模式对话入口（普通/费曼/苏格拉底/MultiAgent）、持久化、记忆提取
- [⚠️] `review_service.py` — 功能冗余，已被 `fsns_service` 替代（待合并删除）

对应 Next.js 页面：

- [x] `/path-generator` — 路线生成功能
- [x] `/workbench` — 三栏工作台（中+右栏待完善）
- [x] `/dashboard` — 看板骨架
- [x] `/review` — 间隔复习页（通过 `/api/memories/*` API 驱动）
- [ ] `/quiz` — 测验页（通过 `/api/quiz/*` API 驱动）
- [ ] `/error-book` — 错题本

详见 [docs/fastapi-migration-plan.md](docs/fastapi-migration-plan.md) 完整迁移计划。

---

## 🛠️ 开发与调试

### 启动全部栈

```bash
# 终端 1: 启动 FastAPI 后端
cd backend && python start_backend.py

# 终端 2: 启动 Next.js 前端
cd/frontend && npm run dev

# 终端 3: (可选) 同时运行 Gradio 用于对比
python launcher.py
```

### 调试技巧

- **API 测试**: 访问 `http://localhost:8000/docs` 查看 Swagger 文档
- **日志输出**: 后端日志在终端 1，前端日志在浏览器 F12 Console
- **数据库**: 直接打开 `kotaemon/user_data/sql.db` 查看 SQLite 数据
- **双跑验证**: Gradio (7860) vs Next.js (3000) 并行运行，对比相同操作的结果

---

## 技术栈

| 层级 | 技术 | 版本/说明 |
|------|------|-----------|
| **后端** | FastAPI | 0.112+ |
| | Uvicorn | ASGI 服务器 |
| | SQLAlchemy 2.0 + SQLModel | ORM |
| | Pydantic v2 | 数据校验 |
| **前端** | Next.js 14 | App Router, Server Components |
| | React 18 | 组件库 |
| | TypeScript | 类型安全 |
| | Tailwind CSS | 样式 |
| | React Query (tanstack-query) | 状态缓存 |
| | Shadcn/UI | 组件库 |
| **桌面** | PyWebView | Edge WebView2 嵌入 |
| **打包** | PyInstaller | Windows exe |
| **数据** | SQLite | 本地存储 (WAL 模式) |
| **记忆算法** | fsrs v6 | FSRS 间隔重复 |
| **LLM** | DeepSeek/GLM/OpenAI/Ollama | 任选 |

---

## 项目结构

```
launcher.py                # 桌面启动器 (PyWebView + 进程编排)
custom_app.py              # Gradio 入口 (备用，即将废弃)
run.bat                  # Gradio 快速启动 (调试用)
setup.bat                # 环境初始化
build_exe.bat            # PyInstaller 打包 exe
pack_portable.bat        # 组装便携版

kotaemon/                # RAG 底座 (fork, 仅读)
├── .env                 # LLM API key
├── .venv/               # Python venv
└── user_data/           # 运行时数据 (sqlite, vector store)

backend/                 # FastAPI 后端 (新主架构)
├── app.py               # FastAPI 应用入口
├── config.py            # 配置
├── deps.py              # DB 依赖注入
├── models/              # SQLAlchemy 模型
├── services/            # 业务服务适配层
└── api/routers/         # REST 端点

frontend/                # Next.js 前端 (新主架构)
├── app/                 # Next.js Pages
├── lib/                 # API 工具
└── components/          # UI 组件

learning_ext/            # 业务逻辑源 (双写源，不被 FastAPI 直接导入)
├── pages/               # Gradio Tab (备用)
├── path_generator/      # 路线生成
├── fsrs_review/         # FSRS 复习
├── quiz/                # 测验
├── progress/            # 进度
├── memory/              # 记忆提取
└── feynman/             # 费曼对话

docs/                    # 技术文档
├── ARCHITECTURE.md      # 架构决策
├── fastapi-migration-plan.md    # FastAPI 迁移计划
└── migration-plan-gradio-to-fastapi.md    # Gradio→FastAPI 方案 (历史参考)
```
