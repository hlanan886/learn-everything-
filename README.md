# LearnEverything — 智能学习引擎

> AI 驱动的个性化学习路径规划与管理平台

## 📋 项目简介

LearnEverything 是一个全栈学习管理系统，利用 AI（LLM）为用户生成个性化学习路径，支持学习进度追踪、间隔复习（FSRS）、知识测验、AI 对话辅导等功能。

## 🏗️ 技术栈

| 层级 | 技术 |
|------|------|
| **前端** | Next.js 14 / React 18 / TypeScript / Tailwind CSS |
| **后端** | FastAPI / SQLAlchemy 2.0 / SQLModel / Pydantic |
| **数据库** | SQLite（开发）/ PostgreSQL（推荐生产） |
| **AI** | OpenAI 兼容 API / Qwen / DeepSeek / Ollama |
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
pip install -r requirements.in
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

## 📁 项目结构

```
learn-everything/
├── frontend/                  # Next.js 14 前端
│   ├── src/
│   │   ├── app/               # 页面路由 (App Router)
│   │   │   ├── page.tsx       # 首页 — 引导页
│   │   │   ├── quick-setup/   # 模型配置
│   │   │   ├── path-generator/# 学习路线生成
│   │   │   ├── workbench/     # 学习工作台
│   │   │   ├── review/        # FSRS 间隔复习
│   │   │   ├── quiz-test/     # 测验考试
│   │   │   ├── dashboard/     # 学习看板
│   │   │   ├── error-book/    # 错题本
│   │   │   └── resource-library/ # 资料库
│   │   ├── components/        # UI 组件
│   │   │   ├── ui/            # 通用组件 (Button, Badge, Toast...)
│   │   │   └── workbench/     # 工作台专用组件
│   │   ├── hooks/             # 自定义 Hooks
│   │   ├── lib/               # API 客户端
│   │   └── styles/            # 全局样式
│   └── package.json
├── backend/                   # FastAPI 后端
│   ├── api/routers/           # API 路由
│   │   ├── projects.py        # 项目管理 (CRUD + roadmap/export)
│   │   ├── nodes.py           # 知识节点管理
│   │   ├── study.py           # 学习路线 + 工作台状态
│   │   ├── quiz.py            # 测验生成 + 批改
│   │   ├── memories.py        # FSRS 间隔复习
│   │   ├── chat.py            # AI 对话 (Feynman/Socrates)
│   │   └── dashboard.py       # 看板统计
│   ├── services/              # 业务逻辑层
│   ├── config.py              # 配置管理
│   └── deps.py                # 依赖注入
├── learning_ext/              # 核心学习引擎 (Gradio 旧版封装)
├── .env.example               # 环境变量模板
├── run.ps1                    # Windows 启动脚本
├── run.bat                    # Windows CMD 启动脚本
└── Makefile                   # Linux 启动脚本
```

## ✨ 功能模块

### 🎯 学习路线 (Path Generator)
- 多字段输入：主题/背景/目标/每周时长
- AI 生成三阶段学习路径 (Base → Strengthen → Sprint)
- 树状预览：节点详情、前置依赖、难度星级
- 手动增删节点微调

### 📚 学习工作台 (Workbench)
- 三栏布局：左侧课程导航 | 中央内容区 | 右侧 AI 助教
- Phase → Chapter → Node 三级树导航
- 节点状态管理 (学习中/已掌握/需加强/跳过)
- 节点内容展示 (教学/笔记/资料)
- 今日任务概览
- AI 对话 (普通答疑 / 费曼技巧 / 苏格拉底式提问)

### 🔄 FSRS 间隔复习 (Review)
- 基于 FSRS 算法的间隔重复
- 卡片翻转交互 (正面 → 背面)
- 四档评分 (Again/Hard/Good/Easy)
- 复习统计和进度追踪

### 📝 温故测验 (Quiz)
- 多题型支持 (单选/多选/填空/判断)
- 实时计时器
- 即时评分与反馈
- 测验历史记录

### 📊 学习看板 (Dashboard)
- 5 列统计卡片 (知识点总数/已掌握/掌握度等)
- 知识点掌握分布图
- 14 天学习热力图
- 环形进度图 (项目完成度)
- 能力雷达图 (4 维度评估)
- 艾宾浩斯遗忘曲线
- 今日概览 + 弱项推荐
- 项目进度追踪 + 本周总结

### ❌ 错题本 (Error Book)
- 自动记录测验错题
- 按错误频率排序
- 查看详情 / 单条删除 / 清空全部

## 🔌 API 概览

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/projects` | GET/POST | 项目列表 / 创建项目 |
| `/api/projects/{id}` | GET/PUT/DELETE | 项目详情 / 更新 / 删除 |
| `/api/projects/{id}/roadmap` | GET | 获取路线图 |
| `/api/nodes/{pid}/nodes` | GET | 项目节点列表 |
| `/api/nodes/{nid}/status` | PATCH | 更新节点状态 |
| `/api/study/{pid}/roadmap` | POST | 生成学习路线 (LLM) |
| `/api/study/{pid}/workbench` | GET | 工作台状态 |
| `/api/memories/{pid}/due` | GET | 待复习卡片 |
| `/api/memories/card/{cid}/review` | POST | 提交复习评分 |
| `/api/quiz/node/{nid}` | GET | 节点测验题目 |
| `/api/quiz/attempt/{nid}` | POST | 提交测验作答 |
| `/api/chat/` | POST | AI 对话 |
| `/api/dashboard/stats` | GET | 看板统计 |

## ⚙️ 环境变量

复制 `.env.example` 为 `.env` 并配置：

```env
OPENAI_API_KEY=sk-your-key-here    # LLM API Key
OPENAI_BASE_URL=https://...         # API 端点 (OpenAI / Qwen / DeepSeek)
LLM_MODEL_NAME=gpt-4o              # 模型名称
DATABASE_URL=sqlite:///./test_database.db  # 数据库
VECTOR_DB_PATH=./chroma_db          # 向量数据库路径
```

## 🔒 安全说明

- `.env` 文件默认被 `.gitignore` 排除，不会提交到版本控制
- 生产环境请使用强随机字符串作为 `JWT_SECRET_KEY`
- 如需部署，建议将 API Key 通过系统环境变量而非 `.env` 注入

## 📃 许可

MIT License — 详见 LICENSE 文件