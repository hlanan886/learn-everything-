# FastAPI + Next.js 迁移方案文档

## 📌 目标

将当前基于 Gradio/Kotaemon 的单体架构，平稳迁移到 FastAPI + Next.js 的分层架构。

## ⚙️ 迁移策略：三阶段并行演进

```
第 0 周 (基准)            第 1-2 周 (迁移中)          第 3 周 (切换完成)
┌─────────┐              ┌──────────────┐             ┌──────────────┐
│ Gradio   │◄──────────►│ FastAPI      │◄────────────►│ FastAPI       │
│ (主界面) │    双跑     │ (业务层)     │    功能等价   │ (仅业务层)    │
└────┬────┘   ◄──────────►└────┬───────┘             └────┬───────┘
     │                        │                         │
     ▼                        ▼                         ▼
 Next.js (骨架) ←────────── Next.js (正在开发) ←────── Next.js (完整前端)

  当前状态                双轨测试期                生产切换
```

### 关键原则

1. **不删除 Gradio** — 保持运行作为备用/调试入口，直到所有功能在 Next.js 上验证通过
2. **服务层解耦** — business logic 从 `learning_ext/` 剥离到新服务，依赖 SQLAlchemy Session 而非硬编码 engine
3. **类型安全** — Pydantic schemas 前后端共享
4. **渐进式替换** — 每个 API 端点在 Next.js 上实现后，再启用该页面的新 UI

---

## 🔧 核心文件清单

### 一、backend/services/fastapi_wrapper.py (新增)

**目的**：包装学习业务逻辑，使其接受 Session 依赖注入，兼容 FastAPI。

需要从以下 `learning_ext/` 模块提取并适配：

| 来源模块 | 函数列表 | 迁移内容 |
|----------|---------|---------|
| `learning_ext/fsrs_review/service.py` | `review_card`, `get_due_cards`, `get_review_stats`, `generate_cards_from_node` → Service 函数，移除对 `engine` 的直接引用 |
| `learning_ext/path_generator/service.py` | `generate_roadmap`, `audit_and_rewrite_roadmap`, `save_roadmap`, `load_roadmap`, `refine_roadmap`, `export_roadmap_bundle`, `import_roadmap_bundle` → 加入 `session: Session` 参数 |
| `learning_ext/progress/study.py` | `get_next_learnable_nodes`, `get_project_progress`, `generate_node_summary_to_db`, `generate_summaries_background`, `save_env_tasks`, `generate_practice_lesson_to_db` → 同上 |
| `learning_ext/project_ops.py` | `delete_project` → 适配为 service 函数 |

### 二、learning_ext/services/__init__.py (新增)

统一导出所有适配后的服务函数，供 FastAPI endpoint 调用。

### 三、backend/services/xxx_service.py (增强)

将现有服务函数从 `learning_ext/services/...` 导入并重包装，添加 FastAPI 专用错误处理和日志。例如：
- `review_service.py` → 调用 `learning_ext.fsrs_review.service`
- `study_service.py` → 调用 `learning_ext.path_generator.service` 和 `learning_ext.progress.study`

### 四、backend/api/routers/xxx.py (完善)

根据 FastAPI 最佳实践，实现完整的 CRUD + 业务操作端点。重点是：
- `/projects.py` - 完整的项目 CRUD
- `/nodes.py` - 知识点节点操作（GET /items, GET /next, PATCH /status）
- `/memories.py` - FSRS review endpoints
- `/chat.py` - SSE streaming chat endpoint (利用 `backend/services/llm_service.chat_with_streaming`)

### 五、frontend/src/lib/api.ts (增强)

统一 Axios 实例：baseURL 从环境变量读取，拦截器处理 token/error。

### 六、Next.js pages (内容填充)

按路由顺序完成：
- `/path-generator.tsx` — ✅ 基本结构已有，补全 API 调用
- `/workbench.tsx` — ✅ 三栏布局，补全 Chatbot 集成
- `/review.tsx` — 🟡 需填充实际数据获取
- `/dashboard.tsx` — ✅ 有框架，补全数据图表
- `/quiz.tsx` — 🟡 待实现
- `/error-book.tsx` — 🟡 待实现

---

## ⚡ 速启动步骤（立即执行）

### Step 1: 修改 launcher.py 启动 FastAPI

```python
# 在 start_gradio_backend 基础上改为：

def start_fastapi_backend(port: int = 8000):
    """启动 FastAPI 后端 (uvicorn)。"""
    env = os.environ.copy()
    env["UVICORN_HOST"] = "127.0.0.1"
    env["UVICORN_PORT"] = str(port)
    
    proc = subprocess.Popen(
        ["uvicorn", "backend.app:app", "--host", "127.0.0.1", "--str", str(port)],
        cwd=str(BASE_DIR),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    return proc
```

并在 `main()` 中调用 `start_fastapi_backend()` + `wait_for_server(8000)`。

### Step 2: 确保 backend/db/env 配置正确

检查 `backend/config.py` 是否有正确的 SQLite URL 指向 Kotaemon 共用数据库：

```python
SQLALCHEMY_DATABASE_URL = f"sqlite+aiosqlie:///./{KH_APP_DATA_DIR}/user_data/sql.db"
```

### Step 3: 构建 service 适配器 (最重要的部分)

创建一个 `learning_ext/services/` 目录，将所有需要用到 db 的函数包装成接受 Session 的版本，**移除对 `ktem.db.engine.engine` 的直接 import**。

---

## 🛠 技术规范

| 层 | 技术栈 | 规范 |
|---|-------|------|
| API Server | FastAPI 0.112 + Uvicorn | Pydantic v2, SQLAlchemy 2.0 (sync + async hybrid) |
| ORM | SQLModel (继承 SQLAlchemy) | 表结构与 learning_ext/db/models 严格对齐 |
| Client | Next.js 14 + React 18 + TypeScript | App Router, Server Components 优先 |
| Styling | Tailwind CSS v3 | 主题色 `#4F46E5` 与 Gradio 保持一致 |
| State Management | React Query (tanstack-query) | 服务端查询缓存 + 自动重试 |
| Auth | Bearer Token (JWT) — placeholder | 当前用 `user_id="default"` 简化 |

---

## 📋 风险与挑战

| 风险 | 缓解方案 |
|------|---------|
| LLM 调用在不同环境下不一致 | 封装 `learning_ext.llm.client.get_llm_client()` 为单例，service 层注入 |
| FSRS 算法版本差异 | 锁定 `fsrs==6.x`，两个环境共用同一 Python env |
| Next.js 与 FastAPI CORS | 在 `backend/app.py` 配置 `allow_origins=["http://3000"]` |
| 内容生成长耗时任务阻塞 UI | 后台线程生成 (如 `generate_summaries_background`)，UI 轮询进度 |

---

## ✅ 成功标准

所有页面在新 Next.js UI 上可独立访问且功能等价于 Gradio Tab：
- [ ] 路线生成 → 调用 FastAPI `/api/roadmap/generate` → JSON 响应 → Markdown 展示
- [ ] 保存项目 → POST `/api/projects` → 返回 project id
- [ ] FSRS 复习 → GET `/api/review/due` → 卡片列表 → 评分 PUT `/api/review/card/{id}`
- [ ] 工作台聊天 → SSE `/api/chat/stream` → 流式文本渲染
- [ ] 看板统计 → GET `/api/dashboard/stats` → ECharts/Headless UI 可视化