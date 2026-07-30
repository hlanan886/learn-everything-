# 📋 LearnEverything 项目交接手册

> 最后更新: 2026-07-30
> 编写目的: 新任维护者快速上手

---

## 一、项目概况

LearnEverything 是一个 AI 驱动的个性化学习管理系统。前端 Next.js 14 + 后端 FastAPI，通过 LLM API 生成学习路径，支持 FSRS 间隔复习、知识测验、学习追踪等完整学习闭环。

**核心业务逻辑**在 `learning_ext/` 目录中，这是旧版 Gradio 应用积累的功能资产，**新后端以适配器模式导入**，切勿删除。

---

## 二、启动方式

### 开发环境
```bash
# Windows（推荐）
.\run.ps1

# 或分步启动
# 终端1: 后端
cd D:\learn-everything-main
.\.venv\Scripts\python.exe -m uvicorn backend.run:app --reload --host 0.0.0.0 --port 8000

# 终端2: 前端
cd D:\learn-everything-main\frontend
npm run dev
```

### 访问地址
- 前端: http://localhost:3000
- API 文档: http://localhost:8000/api/docs
- 后端健康: http://localhost:8000/

---

## 三、架构说明

### 前端架构
```
                 ┌─────────────┐
                 │  Next.js 14  │
                 │  App Router  │
                 └──────┬──────┘
                        │ proxy (/api/*)
                 ┌──────▼──────┐
                 │  FastAPI    │
                 │  localhost  │
                 │  :8000      │
                 └──────┬──────┘
                        │
          ┌─────────────┼─────────────┐
          ▼             ▼             ▼
   ┌──────────┐  ┌──────────┐  ┌──────────┐
   │ SQLite   │  │ ChromaDB │  │ LLM API  │
   │ (数据)   │  │ (向量)   │  │ (Qwen)   │
   └──────────┘  └──────────┘  └──────────┘
```

### 前端路由

| 路径 | 页面 | 说明 |
|------|------|------|
| `/` | 首页 | 引导页 + ASCII 艺术 + 打字机效果 |
| `/quick-setup` | 模型配置 | API Key / 模型选择 / Base URL 配置 |
| `/path-generator` | 学习路线 | 多字段输入 → AI 生成三阶段路径 |
| `/workbench` | 学习工作台 | 三栏布局: 导航 / 内容 / AI 助手 |
| `/review` | 间隔复习 | FSRS 卡片翻转 + 四档评分 |
| `/quiz-test` | 温故测验 | 多题型测验 + 计时 + 评分 |
| `/dashboard` | 学习看板 | 统计卡片 + 图表 + 项目进度 |
| `/error-book` | 错题本 | 错题记录 + 高频排序 |
| `/resource-library` | 资料库 | RAG 搜索（待完善） |

---

## 四、关键文件索引

### 后端路由 (backend/api/routers/)

| 文件 | 前缀 | 端点数 | 说明 |
|------|------|--------|------|
| `projects.py` | `/api/projects` | 7 | 项目 CRUD + roadmap/export |
| `nodes.py` | `/api/nodes` | 5 | 节点 CRUD + 状态更新 + note |
| `study.py` | `/api/study` | 4 | 路线生成 + 工作台 + 复习 + quiz |
| `quiz.py` | `/api/quiz` | 4 | 测验生成 + 批改 + 历史 |
| `memories.py` | `/api/memories` | 4 | FSRS 复习卡片 |
| `chat.py` | `/api/chat` | 1 | AI 对话 (3种模式) |
| `dashboard.py` | `/api/dashboard` | 1 | 看板统计 |
| `auth.py` | `/api/auth` | 0 | 认证骨架 (待实现) |

### 前端页面 (frontend/src/app/)

| 文件 | 组件数 | 依赖组件 |
|------|--------|----------|
| `page.tsx` | 1 | WelcomeModal |
| `quick-setup/page.tsx` | 2 | OnboardingModal |
| `path-generator/page.tsx` | 1 | safeApi, studyApi |
| `workbench/page.tsx` | 10 | ProjectDropdown, CourseDropdown, TodayTasks, NodeHeader, PrereqAccordion, ContentTabs, ActionButtons, Chatbot, AddCourseModal, WelcomeModal |
| `review/page.tsx` | 1 | safeApi |
| `quiz-test/page.tsx` | 3 | NativeSelect, RangeSlider, Button |
| `dashboard/page.tsx` | 5 | StatsCard, ProgressDistribution, Heatmap, DonutChart, RadarChart, ForgettingCurve |
| `error-book/page.tsx` | 1 | — |
| `resource-library/page.tsx` | 1 | — |

---

## 五、常见问题排查

### Q: 前端页面空白
1. 按 F12 打开控制台查看错误
2. 检查 `.next` 缓存: `cd frontend && Remove-Item .next -Recurse -Force`
3. 检查 `NEXT_PUBLIC_API_BASE_URL` 环境变量是否设置
4. 确认后端运行: `curl http://localhost:8000/`

### Q: 后端启动失败
1. 检查端口占用: `netstat -ano | findstr :8000`
2. 确认虚拟环境激活: `.venv\Scripts\python.exe`
3. 检查依赖: `pip install -r backend/requirements.in`
4. 检查 Python 版本: >= 3.11

### Q: API 返回 500
1. 查看后端终端输出的错误堆栈
2. 检查 `.env` 中 API Key 是否正确
3. 检查数据库文件权限

### Q: 工作台显示"选择一个项目节点开始学习"
1. 先去「学习路线」创建项目并生成路线
2. 或确认后端数据库有节点数据
3. 如果 API 无数据，前端会自动创建默认节点

### Q: 学习看板卡在"加载中"
1. 检查 `/api/projects` 是否正常返回
2. 确认前端代理配置 (`next.config.js`)

---

## 六、待办 / 已知问题

### 🔴 阻塞
-暂无—

### 🟡 高优先
- [ ] `GET /api/study/{pid}/workbench` 依赖 `learning_ext` 底层功能，学习引擎内部异常导致降级
- [ ] LLM API 调用需要配置正确的 API Key 和环境变量

### 🟢 低优先
- [ ] 用户认证系统未实现（当前为单用户模式）
- [ ] 生产环境应切换到 PostgreSQL
- [ ] CI/CD 流程待搭建
- [ ] 生产部署的 Nginx 配置需要完善

---

## 七、环境变量参考

```env
# ── LLM 服务配置（必需）───────────────────────────
OPENAI_API_KEY="sk-your-key-here"
OPENAI_BASE_URL=https://api.openai.com/v1
LLM_MODEL_NAME=gpt-4o
EMBEDDING_MODEL=text-embedding-ada-002

# ── JWT 安全配置 ─────────────────────────────────
JWT_SECRET_KEY=your-32-char-random-hex-string
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_MINUTES=1440

# ── 数据库 ────────────────────────────────────────
DATABASE_URL=sqlite:///./test_database.db

# ── 向量存储 ──────────────────────────────────────
VECTOR_DB_PATH=./chroma_db
RAG_MAX_FILE_SIZE_MB=15

# ── 环境 ──────────────────────────────────────────
ENV=development
DEBUG=False
LOG_LEVEL=INFO
FRONTEND_URL=http://localhost:3000
```

---

## 八、技术债务

1. **前端文件格式化** — 部分文件因 PowerShell 写入导致被压缩为单行，目前功能正常但可读性差
2. **TypeScript 类型** — 部分组件使用 `any` 类型，建议逐步完善类型定义
3. **测试覆盖** — 后端有少量测试，前端 E2E 测试待补充
4. **错误处理** — 部分 API 端点返回的报错信息不够具体

---

*本交接文档应与项目代码同步更新。遇到新问题时请在此文档中补充。*