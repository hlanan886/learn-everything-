# LearnEverything — 智能学习引擎

> AI 驱动的个性化学习路径规划与管理平台

## 📋 项目简介

LearnEverything 是一个全栈 AI 学习管理系统：输入学习主题，AI 生成个性化学习路径（DAG 依赖建模），配合 FSRS 间隔复习、AI 测验批改、长期记忆提取、RAG 资料库问答，形成完整的学习闭环。

**核心特性**：
- 🎯 **AI 学习路径**：输入主题 → AI 生成三阶段路径（Base → Strengthen → Sprint），带前置依赖关系
- 💬 **AI 助教**：普通答疑 / 费曼技巧 / 苏格拉底提问 / 多 Agent 链式分析（Planner→Teacher→Critic→Tutor），SSE 流式输出
- 🧠 **长期记忆**：从对话/测验自动提取错题与偏好，个性化后续学习内容
- 🔄 **FSRS 间隔复习**：基于遗忘曲线调度卡片，最优时机复习
- 📁 **RAG 资料库**：上传文档（PDF/DOCX/MD/TXT）→ 向量检索 → 对话引用作答并标注来源

## 🏗️ 技术栈

| 层级 | 技术 |
|------|------|
| **前端** | Next.js 14 / React 18 / TypeScript / Tailwind CSS |
| **后端** | FastAPI / SQLModel / SQLAlchemy 2.0 / Pydantic |
| **数据库** | SQLite（开发）/ PostgreSQL（推荐生产） |
| **AI** | OpenAI 兼容 API / Qwen / DeepSeek / Ollama |
| **向量库** | ChromaDB（RAG 语义检索） |
| **复习算法** | FSRS (Free Spaced Repetition Scheduler) |

## 🚀 快速启动

### 环境要求
- Python ≥ 3.11
- Node.js ≥ 18
- 包管理器: npm

### 一键启动

**Windows:**
```powershell
.\run.ps1      # PowerShell（推荐）
run.bat        # 或 CMD
```

**Linux / macOS:**
```bash
make up
```

### 手动启动

**1. 后端**
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate     # Windows
pip install -r requirements.txt
python -m uvicorn backend.run:app --reload --host 0.0.0.0 --port 8000
```

**2. 前端**
```bash
cd frontend
npm install
npm run dev
```

**3. 访问**
- 前端: http://localhost:3000
- API 文档: http://localhost:8000/api/docs
- 后端健康检查: http://localhost:8000/

### 测试
```bash
make test                  # 或: cd backend && python -m pytest tests/ -v
cd frontend && npm run typecheck   # 前端类型检查
```

## 🎬 新手指南（首次使用）

首次进入自动弹出 **5 步分步向导**，带你完成主流程：

1. 🔑 **配置模型** — 填入 API Key + 选择模型 + Embedding 模型（一次性配置，全局生效，刷新不丢失）
2. 🎯 **规划学习路线** — 输入主题，AI 生成三阶段学习路径
3. 📚 **开始学习** — 在工作台逐节攻克，AI 助教随时答疑
4. 📝 **巩固与检验** — 间隔复习卡片 + 温故测验 + 错题回炉
5. 📊 **追踪与资料** — 看板看进度 + 资料库上传文档做 RAG 问答

向导第 2 步内嵌 **「AI 学习闭环」流程图**，直观展示路径 DAG / FSRS / 长期记忆 / RAG 如何协同。

顶部导航精简为 6 个 Tab：**配置模型 · 学习路线规划 · 学习工作台 · 温故测验 · 资料库 · 学习看板**（复习/测验/错题本已合并到"温故测验"页内）。

## 📁 项目结构

```
learn-everything/
├── frontend/                  # Next.js 14 前端
│   └── src/
│       ├── app/               # 页面路由 (App Router)
│       │   ├── quick-setup/   # 模型配置（API Key 全局配置）
│       │   ├── path-generator/# 学习路线生成 + 质量审计确认
│       │   ├── workbench/     # 学习工作台（三栏：导航/内容/AI助教）
│       │   ├── quiz-test/     # 温故测验（复习+测验+错题 合并页）
│       │   ├── resource-library/ # 资料库（RAG 上传/检索）
│       │   └── dashboard/     # 学习看板
│       ├── components/
│       │   ├── onboarding/    # 全屏 5 步新手指南
│       │   ├── workbench/     # 工作台组件（Chatbot/ReviewPanel 等）
│       │   └── ui/            # 通用组件
│       ├── lib/
│       │   ├── api.ts         # API 客户端（含 chatApi/ragApi/configApi）
│       │   └── llm-config.tsx # LLM 配置全局 Store（localStorage+同步后端）
│       ├── hooks/             # 自定义 Hooks
│       └── styles/            # 全局样式（深空流光主题）
├── backend/                   # FastAPI 后端
│   ├── api/routers/           # API 路由
│   │   ├── config.py          # LLM 配置同步 (/api/config/llm)
│   │   ├── projects.py        # 项目管理 + 路线覆盖确认门
│   │   ├── nodes.py           # 知识节点 + AI 重新生成内容
│   │   ├── study.py           # 学习路线 + 工作台状态
│   │   ├── quiz.py            # 测验生成 + AI 批改 + 记忆提取
│   │   ├── memories.py        # FSRS 复习 + 记忆提取触发
│   │   ├── chat.py            # AI 对话（含 SSE 流式 + RAG 引用）
│   │   ├── rag.py             # 资料库上传/检索/文件列表
│   │   └── dashboard.py       # 看板统计
│   ├── services/              # 业务逻辑层（RAG/FSRS/Study）
│   ├── tests/                 # pytest 测试集（9 个测试）
│   ├── config.py              # 配置管理
│   └── deps.py                # 依赖注入
├── learning_ext/              # 核心学习引擎
│   ├── llm/client.py          # LLM 封装（重试/限流/JSON容错）
│   ├── memory/                # 长期记忆（提取/存储/注入）
│   ├── multiagent/            # 多 Agent 链式协作
│   ├── path_generator/        # 学习路径生成 + 质量审计
│   ├── config_store.py        # LLM 运行时配置存储
│   └── db/engine.py           # 统一数据库引擎
├── .env.example               # 环境变量模板
├── run.ps1 / run.bat          # Windows 启动脚本
└── Makefile                   # Linux 启动 + 测试
```

## ✨ 功能模块

### ⚡ 配置模型（Quick Setup）
- 一次输入 API Key，全局生效，**刷新不丢失**（localStorage + 后端同步）
- 模型 provider 选择（GPT / Claude / DeepSeek / 自定义）+ Embedding 模型
- 顶栏「已配置 API Key」状态标识 + 一键清除
- 配置自动同步后端（`/api/config/llm`），后端 AI 调用直接使用

### 🎯 学习路线规划（Path Generator）
- 多字段输入：主题/背景/目标/每周时长
- AI 生成三阶段学习路径（Base → Strengthen → Sprint）+ 质量审计评分
- **路线覆盖确认门**：质量不足（<80 分）拒绝替换，避免误清空学习数据

### 📚 学习工作台（Workbench）
- 三栏布局：左侧课程导航 | 中央内容区 | 右侧 AI 助教
- 节点状态管理（学习中/已掌握/需加强/跳过）
- 节点内容 AI 生成 / 重新生成
- 今日任务概览

### 💬 AI 助教（Chat）
- 四种模式：普通答疑 / 费曼技巧 / 苏格拉底提问 / **多 Agent 协作**
- **SSE 流式输出**（打字机效果，可中途取消）
- **RAG 引用溯源**：回答标注来源文档编号
- 对话持久化 + 结束总结时**自动提取长期记忆**

### 📝 温故测验（Quiz Test，合并复习/测验/错题）
- **间隔复习**：FSRS 卡片翻转 + 四档评分（Again/Hard/Good/Easy）
- **查漏测验**：AI 出题（单选/多选/填空/判断）→ AI 批改 → 错题自动入错题本
- **错题本**：按错误频率排序，查看/删除/清空

### 📁 资料库（RAG）
- 上传 PDF/DOCX/MD/TXT/HTML（≤15MB），自动分块索引
- 语义检索，显示来源文件/相关度/页码
- 对话回答引用文档内容并标注来源编号

### 📊 学习看板（Dashboard）
- 统计卡片 + 知识点掌握分布 + 14 天热力图
- 环形进度图 + 能力雷达图 + 艾宾浩斯遗忘曲线
- 今日概览 + 弱项推荐 + 项目进度追踪

## 🔌 API 概览

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/config/llm` | POST | 保存 LLM 配置（Key/模型/embedding） |
| `/api/config/llm/status` | GET | 查询配置状态（脱敏） |
| `/api/config/llm/clear` | POST | 清除 LLM 配置 |
| `/api/projects` | GET/POST | 项目列表 / 创建项目 |
| `/api/projects/{id}` | GET/PUT/DELETE | 项目详情 / 更新 / 删除 |
| `/api/projects/{id}/roadmap` | GET/PUT | 获取路线 / 覆盖路线（带质量确认门） |
| `/api/nodes/{pid}/nodes` | GET | 项目节点列表 |
| `/api/nodes/{nid}/status` | PATCH | 更新节点状态 |
| `/api/nodes/{nid}/regenerate` | POST | AI 重新生成节点内容 |
| `/api/study/{pid}/roadmap` | POST | 生成学习路线 (LLM) |
| `/api/study/{pid}/workbench` | GET | 工作台状态 |
| `/api/quiz/generate` | POST | AI 出题 |
| `/api/quiz/attempt/{nid}` | POST | 提交作答（AI 批改 + 记忆提取） |
| `/api/quiz/history/{nid}` | GET | 测验历史 |
| `/api/memories/{pid}/due` | GET | 待复习卡片 |
| `/api/memories/card/{cid}/review` | POST | 提交复习评分 |
| `/api/memories/extract` | POST | 触发记忆提取（费曼总结/手动总结） |
| `/api/chat/` | POST | AI 对话 |
| `/api/chat/stream` | POST | AI 对话（SSE 流式） |
| `/api/rag/upload/file` | POST | 上传文档（multipart） |
| `/api/rag/search` | POST | 语义检索 |
| `/api/rag/files` | GET | 已入库文件列表 |
| `/api/rag/status` | GET | 向量索引状态 |
| `/api/rag/reset` | POST | 重置索引 |
| `/api/dashboard/stats` | GET | 看板统计 |

## ⚙️ 环境变量

复制 `.env.example` 为 `.env` 并配置：

```env
# ── LLM 服务配置（必需）───────────────────────────
OPENAI_API_KEY=sk-your-key-here    # LLM API Key
OPENAI_BASE_URL=https://...        # API 端点 (OpenAI / Qwen / DeepSeek / 阿里云 DashScope)
LLM_MODEL_NAME=gpt-4o              # 对话模型
EMBEDDING_MODEL=text-embedding-v3  # Embedding 模型（与 base_url 提供方匹配）

# ── 数据库 ─────────────────────────────────────────
DATABASE_URL=sqlite:///D:/learn-everything-main/test_database.db  # 绝对路径

# ── 向量库 ─────────────────────────────────────────
VECTOR_DB_PATH=./chroma_db          # ChromaDB 持久化目录
RAG_MAX_FILE_SIZE_MB=15             # 单文件上传上限（MB）
CHUNK_SIZE=1000                     # 文本分块大小
CHUNK_OVERLAP=100                   # 分块重叠

# ── 环境 ───────────────────────────────────────────
ENV=development
DEBUG=False
LOG_LEVEL=INFO
```

**也可以在 ⚡ 配置模型 页面输入 Key/模型/Embedding，无需手动改 .env**（配置自动同步后端，刷新不丢失）。

## 🔒 安全说明

- `.env`、`llm_config.json`（运行时配置落盘）、数据库、向量库均被 `.gitignore` 排除，不会提交到版本控制
- 生产环境请使用强随机字符串作为 `JWT_SECRET_KEY`
- 部署时建议将 API Key 通过系统环境变量注入，而非前端传入（当前为个人本地使用设计）

## 🧪 测试

- 后端：`cd backend && python -m pytest tests/ -v`（9 个测试：chat/quiz/roadmap 冒烟 + 确认门）
- 前端：`cd frontend && npm run typecheck`（tsc 全量类型检查）
- CI：`.github/workflows/ci.yml` 自动跑 pytest + coverage

## 📃 许可

MIT License — 详见 LICENSE 文件
