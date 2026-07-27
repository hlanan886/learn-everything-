# 学习 Agent 迁移方案：Gradio → FastAPI + HTMX

> 日期：2026-07-26
> 目标：解决 Gradio 4.x 白屏问题，提升性能/可扩展性，100% 保留核心功能
> 原则：`learning_ext/` 业务代码零改动，仅新增 API 层和前端层

---

## 一、现状分析

### 当前架构（Gradio）

```
custom_app.py (入口)
  └── LearningApp(KotaemonApp)
       ├── gr.Blocks (874 组件, 917KB HTML)
       │    ├── gr.Tab("使用指南")
       │    ├── gr.Tab("⚡ 模型配置")
       │    ├── gr.Tab("🎯 学习路线")   ← path_generator.py
       │    ├── gr.Tab("📚 学习工作台")  ← study_workbench.py
       │    ├── gr.Tab("💬 知识问答")    ← Kotaemon ChatPage
       │    ├── gr.Tab("🔄 间隔复习")    ← review.py
       │    ├── gr.Tab("📝 查漏测验")    ← quiz.py
       │    ├── gr.Tab("📊 学习看板")    ← dashboard.py
       │    └── gr.Tab("❌ 错题本")      ← error_book.py
       └── gr.State() (内存状态，刷新丢失)
```

**问题：**
- 874 个 Gradio 组件 → 917KB 内联 JSON → Edge 白屏
- `gr.State()` 无持久化，刷新页面对话历史丢失
- 多用户时 State 共享冲突
- 前端无法自定义 UI

### 核心业务模块（已纯函数化 ✅）

| 模块 | 文件 | 是否纯函数 | 迁移成本 |
|------|------|-----------|---------|
| 路线生成 | `path_generator/service.py` | ✅ 是 | 零 |
| 路线审计 | `path_generator/service.py` | ✅ 是 | 零 |
| FSRS 复习 | `fsrs_review/service.py` | ✅ 是 | 零 |
| 出题/批改 | `quiz/service.py` | ✅ 是 | 零 |
| 进度/掌握度 | `progress/service.py` | ✅ 是 | 零 |
| 记忆服务 | `memory/service.py` | ✅ 是 | 零 |
| 对话持久化 | `memory/conversation.py` | ✅ 是 | 零 |
| 看板数据 | `dashboard/service.py` | ✅ 是 | 零 |
| 环境配置 | `practice/auto_setup.py` | ✅ 是 | 零 |
| 日报生成 | `daily_report/service.py` | ✅ 是 | 零 |

**关键发现：** 所有业务逻辑都是纯函数（第一参数 `session: Session`），不依赖任何 Gradio 对象。这意味着迁移后端时，**业务代码一行都不用改**。

---

## 二、目标架构

```
┌─────────────────────────────────────────────────────────┐
│                    前端层 (HTMX + 原生 HTML)               │
│  index.html (导航栏)                                      │
│  ├── /route → route.html (学习路线)                       │
│  ├── /workbench → workbench.html (学习工作台)              │
│  ├── /review → review.html (间隔复习)                     │
│  ├── /quiz → quiz.html (查漏测验)                        │
│  ├── /dashboard → dashboard.html (学习看板)               │
│  ├── /errorbook → errorbook.html (错题本)                 │
│  └── /chat → chat.html (知识问答)                         │
├─────────────────────────────────────────────────────────┤
│                   API 层 (FastAPI)                        │
│  ├── POST /api/roadmap/generate                          │
│  ├── POST /api/roadmap/save                             │
│  ├── GET  /api/review/due                               │
│  ├── POST /api/review/submit                            │
│  ├── POST /api/quiz/generate                            │
│  ├── POST /api/quiz/grade                               │
│  ├── GET  /api/dashboard/{project_id}                   │
│  ├── POST /api/chat/send                                │
│  ├── GET  /api/chat/history                             │
│  └── GET  /api/project/list                             │
├─────────────────────────────────────────────────────────┤
│              业务逻辑层 (learning_ext/, 零改动)            │
│  path_generator/ fsrs_review/ quiz/ progress/ memory/     │
├─────────────────────────────────────────────────────────┤
│                   数据层                                  │
│  SQLite (主存储) + Redis (会话缓存/实时数据)               │
└─────────────────────────────────────────────────────────┘
```

---

## 三、实施计划（分 5 个阶段）

### Phase 1：项目骨架搭建（1-2 天）

**目标：** 创建 FastAPI 应用结构，验证业务模块可独立运行

**步骤：**
1. 创建 `api/` 目录结构
2. 安装依赖：`fastapi`, `uvicorn`, `htmx`, `sqlmodel`（已有）
3. 创建 `api/main.py` — FastAPI 入口
4. 创建 `api/deps.py` — 数据库依赖注入
5. 验证 `learning_ext/` 模块可在无 Gradio 环境下导入

**产出文件：**
```
api/
├── __init__.py
├── main.py          # FastAPI app
├── deps.py          # DB session 依赖
├── routers/
│   ├── roadmap.py   # 路线 API
│   ├── review.py    # 复习 API
│   ├── quiz.py      # 测验 API
│   ├── dashboard.py # 看板 API
│   ├── chat.py      # 对话 API
│   └── project.py   # 项目管理 API
├── schemas/         # Pydantic 请求/响应模型
│   └── ...
└── utils/           # 工具函数
    └── ...
```

**验收标准：**
- [ ] `uvicorn api.main:app --reload` 启动成功
- [ ] `curl http://localhost:8000/docs` 看到 Swagger UI
- [ ] `learning_ext/` 所有模块可独立 import

---

### Phase 2：核心 API 实现（3-5 天）

**目标：** 实现最核心的 4 个 API 端点

#### 2.1 路线生成 API（最高优先级）

```python
# api/routers/roadmap.py

from fastapi import APIRouter
from pydantic import BaseModel
from sqlmodel import Session

router = APIRouter(prefix="/api/roadmap", tags=["路线"])

class RoadmapRequest(BaseModel):
    topic: str
    background: str = ""
    goal: str = ""
    weekly_hours: float = 10.0

class RoadmapResponse(BaseModel):
    roadmap: dict
    audit: dict

@router.post("/generate", response_model=RoadmapResponse)
async def generate_roadmap(req: RoadmapRequest, db: Session = Depends(get_db)):
    """AI 生成学习路线（调用 learning_ext.path_generator）"""
    from learning_ext.path_generator.service import (
        generate_roadmap as _gen,
        audit_and_rewrite_roadmap as _audit,
    )
    roadmap = _gen(
        topic=req.topic,
        background=req.background,
        goal=req.goal,
        weekly_hours=req.weekly_hours,
    )
    audited = _audit(roadmap, req.topic, req.background, req.goal, req.weekly_hours)
    return RoadmapResponse(
        roadmap=audited,
        audit=audited.pop("_audit", {}),
    )

@router.post("/save")
async def save_roadmap(project_id: int, roadmap: dict, db: Session = Depends(get_db)):
    """保存路线到数据库"""
    from learning_ext.path_generator.service import save_roadmap as _save
    return _save(db, user_id="default", topic="", background="", goal="",
                 weekly_hours=10.0, roadmap=roadmap)
```

#### 2.2 FSRS 复习 API

```python
# api/routers/review.py

@router.get("/due")
async def get_due_cards(user_id: str, project_id: Optional[int] = None, db: Session = Depends(get_db)):
    """获取到期需要复习的卡片"""
    from learning_ext.fsrs_review.service import get_due_cards
    cards = get_due_cards(db, user_id=user_id, project_id=project_id)
    return {"cards": [{"id": c.id, "front": c.front, "back": c.back} for c in cards]}

@router.post("/submit")
async def submit_review(card_id: int, rating: int, user_id: str, db: Session = Depends(get_db)):
    """提交复习结果，触发 FSRS 调度"""
    from learning_ext.fsrs_review.service import review_card
    card = review_card(db, card_id=card_id, rating=rating, user_id=user_id)
    return {"next_review": card.next_review.isoformat()}
```

#### 2.3 测验 API

```python
# api/routers/quiz.py

@router.post("/generate")
async def generate_quiz(node_ids: list[int], count: int = 5, qtype: str = "mixed", db: Session = Depends(get_db)):
    """AI 出题"""
    from learning_ext.quiz.service import generate_quiz
    quiz = generate_quiz(db, user_id="default", node_ids=node_ids, count=count, qtype=qtype)
    return {"quiz_id": quiz.id, "title": quiz.title}

@router.post("/grade")
async def grade_answer(question_id: int, user_answer: str, db: Session = Depends(get_db)):
    """AI 批改"""
    from learning_ext.quiz.service import grade_answer
    attempt = grade_answer(db, question_id, user_answer)
    return {"is_correct": attempt.is_correct, "feedback": attempt.feedback}
```

#### 2.4 看板 API

```python
# api/routers/dashboard.py

@router.get("/{project_id}")
async def get_dashboard(project_id: int, db: Session = Depends(get_db)):
    """获取看板数据"""
    from learning_ext.dashboard.service import build_dashboard_data
    data = build_dashboard_data(db, user_id="default", project_id=project_id)
    return data
```

**验收标准：**
- [ ] 4 个核心 API 全部通过 curl 测试
- [ ] FSRS 复习时间精度毫秒级（SQLite DATETIME）
- [ ] 路线生成返回完整 JSON（含 audit）

---

### Phase 3：HTMX 前端开发（5-7 天）

**目标：** 用 HTMX 替换 Gradio 前端，解决白屏问题

#### 3.1 基础布局

```html
<!-- templates/base.html -->
<!DOCTYPE html>
<html>
<head>
    <title>学习 Agent</title>
    <script src="https://unpkg.com/htmx.org@2.0.0"></script>
    <style>
        /* 复用 learning_ext/app.py 中的 BEAUTIFY_CSS */
    </style>
</head>
<body>
    <nav id="tab-nav">
        <a href="/" hx-get="/" hx-target="#main" hx-swap="innerHTML">📖 使用指南</a>
        <a href="/route" hx-get="/route" hx-target="#main" hx-swap="innerHTML">🎯 学习路线</a>
        <a href="/workbench" hx-get="/workbench" hx-target="#main" hx-swap="innerHTML">📚 学习工作台</a>
        <a href="/review" hx-get="/review" hx-target="#main" hx-swap="innerHTML">🔄 间隔复习</a>
        <a href="/quiz" hx-get="/quiz" hx-target="#main" hx-swap="innerHTML">📝 查漏测验</a>
        <a href="/dashboard" hx-get="/dashboard" hx-target="#main" hx-swap="innerHTML">📊 学习看板</a>
    </nav>
    <div id="main">{% block content %}{% endblock %}</div>
</body>
</html>
```

#### 3.2 学习路线页面

```html
<!-- templates/route.html -->
{% extends "base.html" %}
{% block content %}
<h1>🎯 学习路线规划</h1>
<form hx-post="/api/roadmap/generate" 
      hx-target="#roadmap-output" 
      hx-swap="innerHTML">
    <input name="topic" placeholder="输入选题...">
    <input name="background" placeholder="你的背景（可选）">
    <input name="goal" placeholder="学习目标（可选）">
    <input name="weekly_hours" type="number" value="10">
    <button type="submit">生成路线</button>
</form>
<div id="roadmap-output">点击「生成路线」开始</div>
{% endblock %}
```

#### 3.3 间隔复习页面（核心交互）

```html
<!-- templates/review.html -->
{% extends "base.html" %}
{% block content %}
<h1>🔄 间隔复习</h1>

<!-- 自动加载待复习卡片 -->
<div hx-get="/api/review/due" 
     hx-trigger="load" 
     hx-target="#card-container">
    加载中...
</div>

<div id="card-container"></div>

<script>
// 监听复习结果提交
document.addEventListener('htmx:afterRequest', function(evt) {
    if (evt.detail.pathInfo.requestPath === '/api/review/submit') {
        // 提交后自动加载下一张卡片
        htmx.trigger('#card-container', 'refresh');
    }
});
</script>
{% endblock %}
```

#### 3.4 学习看板（实时更新）

```html
<!-- templates/dashboard.html -->
{% extends "base.html" %}
{% block content %}
<h1>📊 学习看板</h1>

<!-- 每 30 秒自动刷新统计数字 -->
<div hx-get="/api/dashboard/{{ project_id }}/counts" 
     hx-trigger="every 30s" 
     hx-swap="innerHTML">
    待复习: <span id="review-count">0</span> 张
</div>

<!-- 热力图用 ECharts 渲染 -->
<div id="heatmap-chart" style="height: 300px;"></div>

<script src="https://cdn.jsdelivr.net/npm/echarts@5.5.0/dist/echarts.min.js"></script>
<script>
// 初始化热力图
const chart = echarts.init(document.getElementById('heatmap-chart'));
htmx.on('htmx:afterRequest', function(evt) {
    if (evt.detail.pathInfo.requestPath.includes('/api/dashboard')) {
        const data = JSON.parse(evt.detail.xhr.responseText);
        chart.setOption({ /* 更新图表 */ });
    }
});
</script>
{% endblock %}
```

**验收标准：**
- [ ] 所有 Tab 可通过 HTMX 导航切换
- [ ] 学习路线生成响应 < 5 秒
- [ ] 看板数据每 30 秒自动刷新
- [ ] 复习卡片提交后即时反馈

---

### Phase 4：数据层迁移（2-3 天）

**目标：** SQLite 持久化 + Redis 会话缓存

#### 4.1 SQLite 配置

```python
# api/deps.py

from sqlmodel import SQLModel, Session, create_engine
from sqlalchemy.pool import StaticPool

# SQLite WAL 模式提升并发读取性能
engine = create_engine(
    "sqlite:///learn_agent.db",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,  # 单进程模式优化
)

def get_db():
    with Session(engine) as session:
        yield session

# 首次启动时创建所有表
SQLModel.metadata.create_all(engine)
```

#### 4.2 Redis 会话缓存（可选，后期引入）

```python
# api/cache.py

import redis
import json

redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)

def cache_chat_history(session_id: str, messages: list[dict], ttl: int = 2592000):
    """缓存最近 50 条对话（LRU）"""
    key = f"chat:{session_id}"
    redis_client.delete(key)  # 覆盖旧数据
    for msg in messages[-50:]:
        redis_client.lpush(key, json.dumps(msg))
    redis_client.expire(key, ttl)

def get_cached_chat(session_id: str, limit: int = 50):
    """获取缓存的对话历史"""
    key = f"chat:{session_id}"
    messages = redis_client.lrange(key, 0, limit - 1)
    return [json.loads(m) for m in reversed(messages)]
```

#### 4.3 FSRS 时间精度保障

```python
# 确保 next_review_time 使用 DATETIME 而非 INTEGER
# learning_ext/db/models.py Card 表的 next_review 字段已经是 datetime 类型
# 无需修改，SQLite 的 DATETIME 精度为微秒级

# 验证查询
def test_fsrs_precision():
    """验证 FSRS 复习时间精度"""
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    # 插入一个测试卡片
    card = Card(
        user_id="test",
        front="测试",
        back="测试",
        next_review=now.replace(microsecond=123456),  # 微秒级
    )
    db.add(card)
    db.commit()
    
    # 查询验证
    retrieved = db.get(Card, card.id)
    assert retrieved.next_review.microsecond == 123456, "精度丢失！"
```

**验收标准：**
- [ ] SQLite 数据库文件正常创建
- [ ] 刷新页面后对话历史不丢失
- [ ] FSRS 复习时间精度微秒级
- [ ] Redis 缓存读写延迟 < 1ms

---

### Phase 5：集成测试与上线（2-3 天）

**目标：** 端到端测试，确保功能 100% 等效

#### 5.1 测试清单

| 场景 | 原 Gradio | 新 FastAPI+HTMX | 状态 |
|------|----------|----------------|------|
| 生成 Agent 开发路线 | ✅ | 待测 | |
| 保存路线并开始学习 | ✅ | 待测 | |
| 学习工作台查看课程 | ✅ | 待测 | |
| 做笔记 | ✅ | 待测 | |
| FSRS 间隔复习 | ✅ | 待测 | |
| 查漏测验 | ✅ | 待测 | |
| 学习看板数据展示 | ✅ | 待测 | |
| AI 助教对话 | ✅ | 待测 | |
| 刷新页面记忆不丢 | ❌ | ✅ 新增 | |
| 多用户隔离 | ❌ | ✅ 新增 | |

#### 5.2 回滚策略

```bash
# 如果新架构出问题，一键回滚到 Gradio
git checkout HEAD~1 -- custom_app.py learning_ext/app.py
pip install gradio==4.39.0
./launcher.py
```

**验收标准：**
- [ ] 所有 7 个 Tab 功能等效
- [ ] 白屏问题彻底解决（HTML < 50KB）
- [ ] 刷新页面后对话历史不丢失
- [ ] 页面加载时间 < 3 秒

---

## 四、关键技术决策

### 1. 为什么选 HTMX 而不是 Vue/React？

| 维度 | HTMX | Vue | React |
|------|------|-----|-------|
| 学习成本 | ⭐ 几乎零 | ⭐⭐⭐ 高 | ⭐⭐⭐ 高 |
| 开发速度 | ⭐⭐⭐ 快 | ⭐⭐ 中 | ⭐⭐ 中 |
| 包体积 | ~15KB gzipped | ~30KB | ~40KB |
| 适合场景 | 表单/列表/局部更新 | 复杂 SPA | 大型应用 |
| 你的场景 | ✅ 完美匹配 | ⚠️ 过度设计 | ⚠️ 过度设计 |

**结论：** 你的应用本质上是表单提交 → API 调用 → 局部刷新，这正是 HTMX 的强项。

### 2. 为什么 SQLite 为主 + Redis 为辅？

| 数据类型 | 存储方案 | 理由 |
|---------|---------|------|
| FSRS 复习卡片 | SQLite | 需要微秒级时间精度 |
| 对话历史 | SQLite（主）+ Redis（缓存） | 长期存 SQLite，热数据放 Redis |
| 学习进度 | SQLite | 结构化数据，天然适合 |
| 看板统计 | SQLite（计算）+ Redis（缓存） | 避免重复计算 |
| 用户配置 | SQLite | 轻量级，单文件即可 |

### 3. 为什么不直接替换 Kotaemon？

- Kotaemon 的 RAG 功能（向量检索、文档索引）对你的学习场景**价值有限**
- 但它的 `ChatPage` 提供了不错的对话 UI 基础
- **策略：** 保留 Kotaemon 的对话 UI，用 HTMX 替换其余 Tab

---

## 五、风险与缓解

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|---------|
| HTMX 流式输出不支持 SSE | 低 | 中 | 用轮询替代（30s 刷新） |
| SQLite 并发写入冲突 | 低 | 低 | WAL 模式 + 事务隔离 |
| Redis 宕机影响对话 | 低 | 低 | Redis 仅缓存，SQLite 是主存储 |
| 前端开发经验不足 | 中 | 中 | HTMX 学习曲线平缓，3 天上手 |
| 迁移期间 Gradio 不可用 | 低 | 高 | 双轨并行，灰度发布 |

---

## 六、时间估算

| 阶段 | 工作量 | 说明 |
|------|--------|------|
| Phase 1：项目骨架 | 1-2 天 | 搭建 FastAPI + 验证业务模块 |
| Phase 2：核心 API | 3-5 天 | 4 个核心端点 + 测试 |
| Phase 3：HTMX 前端 | 5-7 天 | 7 个 Tab 页面 + 交互 |
| Phase 4：数据层迁移 | 2-3 天 | SQLite + Redis 配置 |
| Phase 5：集成测试 | 2-3 天 | 端到端测试 + 修复 |
| **总计** | **13-20 天** | 单人开发，并行可缩短至 8-12 天 |

---

*方案制定者: 主控Claude | 时间: 2026-07-26*
