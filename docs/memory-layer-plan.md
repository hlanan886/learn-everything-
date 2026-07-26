# Agent Memory Layer (Mem0) 集成实施方案

## 一、现状诊断

### 当前问题
1. **user_id 硬编码**: `ktem.app.BasePage.user_id = gr.State("default")`，所有 service 方法都传 "default"
2. **对话历史在内存中**: `_chat_history = gr.State([])`，页面刷新即丢失
3. **无用户画像**: LearningProject 有 `background` 字段但从未被 AI 用于生成内容
4. **项目间孤岛**: KnowledgeNode 只关联 project_id，没有跨项目的用户级知识图谱
5. **FSRS 只管复习间隔**: 不记录用户的学习行为模式、错误类型、偏好

### 已有基础设施可复用
- Kotaemon 的 SQLite engine (`ktem.db.engine.engine`)
- LLM 配置 (`learning_ext.llm.client` 读 `.env`)
- Embedding 系统 (`kotaemon.embeddings.*` 有多种后端: OpenAI, fastembed, TEI endpoint)
- `LearningProject.background` 字段已存在但未被利用

---

## 二、总体架构设计

```
                    ┌─────────────────────┐
                    │   learning_ext/     │
                    │   memory/           │
                    │   ├── store.py      │  ← Mem0 storage backend (SQLite + Chroma)
                    │   ├── client.py     │  ← Mem0 API wrapper (add/get/search/update/history)
                    │   ├── extractor.py  │  ← 从对话/测验/复习中提取记忆
                    │   ├── injector.py   │  ← 将记忆注入 prompt
                    │   └── migrations.py │  ← 现有数据 → 记忆层迁移
                    └─────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
   ┌────────────────┐ ┌──────────────┐ ┌──────────────┐
   │ _chat_send()   │ │ quiz/        │ │ feynman/     │
   │ (助教对话)     │ │ service.py   │ │ service.py   │
   │ → inject mem   │ │ → extract    │ │ → extract    │
   └────────────────┘ └──────────────┘ └──────────────┘
              │
              ▼
   ┌─────────────────────────┐
   │ Mem0 Core (pip install) │
   │ add(user_id, message)   │
   │ get(user_id)            │
   │ search(query, user_id)  │
   │ update(memory_id, data) │
   │ history(user_id)        │
   └─────────────────────────┘
```

### 核心设计原则
1. **Mem0 是可选依赖** — 不安装 mem0ai 时，memory 模块返回空列表，不影响现有功能
2. **三层存储** — 结构化表(SQLite) + 向量索引(ChromaDB/SQLite-VSS) + Mem0 metadata
3. **提取与注入解耦** — extractor 负责从行为中提炼记忆，injector 负责注入 prompt，互不依赖

---

## 三、Phase 1: 基础记忆层（最高价值、最低风险）

**目标**: 记住用户是谁、喜欢怎么学、上次聊到哪了。

### 3.1 新增数据模型

文件: `learning_ext/db/models.py` — 追加以下模型

```python
class UserMemory(SQLModel, table=True):
    """结构化用户记忆 (Mem0 之外也可直接查询)"""
    __tablename__ = "le_user_memory"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    category: str = Field(description="profile|behavior|preference|error_pattern|conversation_state")
    key: str = Field(description="记忆键, 如 'learning_style', 'last_feynman_node'")
    value: str = Field(description="JSON 序列化值")
    confidence: float = Field(default=1.0, description="0-1, 置信度")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ConversationSession(SQLModel, table=True):
    """持久化对话会话 (解决 _chat_history 丢失问题)"""
    __tablename__ = "le_conversation_session"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    project_id: Optional[int] = Field(default=None, foreign_key="le_project.id")
    node_id: Optional[int] = Field(default=None, foreign_key="le_knode.id")
    session_type: str = Field(default="assistant", description="assistant|feynman|socrates")
    messages: str = Field(description="JSON 数组: [{role, content}]")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
```

**为什么不在 Mem0 里存全部？**
- Mem0 擅长语义搜索（"用户擅长什么"），但不擅长精确查询（"上次的 Feynman 对话进行到哪了？"）
- 结构化表做精确查找，Mem0 做语义发现，互补

### 3.2 Memory Store 实现

文件: `learning_ext/memory/store.py`

```python
"""用户记忆的 CRUD — 不依赖 Mem0，纯 SQLite 操作。"""

class MemoryStore:
    """轻量结构化记忆存储。

    每个记忆 = (user_id, category, key) 三元组唯一。
    value 存 JSON string，支持嵌套结构。
    """

    def get(self, session: Session, user_id: str, category: str, key: str) -> Any | None
    def upsert(self, session: Session, user_id, category, key, value, confidence=1.0) -> UserMemory
    def delete(self, session: Session, user_id, category, key) -> bool
    def list_by_category(self, session: Session, user_id, category) -> list[UserMemory]
    def save_conversation(self, session, user_id, messages, session_type="assistant", node_id=None, project_id=None) -> ConversationSession
    def load_conversation(self, session, user_id, session_type="assistant", node_id=None, limit=1) -> ConversationSession | None
```

### 3.3 对话历史持久化

修改 `learning_ext/pages/study_workbench.py` 的 `_chat_send()` 方法：

```python
def _chat_send(self, message, node_id, history):
    # ... 现有逻辑不变 ...
    final_history = new_history + [{"role": "assistant", "content": reply}]

    # 新增: 持久化到数据库
    try:
        with Session(engine) as s:
            from learning_ext.memory.store import MemoryStore
            MemoryStore.save_conversation(
                s,
                user_id=self._app.user_id.value,  # 从 app 获取真实 user_id
                messages=final_history,
                session_type="assistant",
                node_id=int(node_id) if node_id else None,
                project_id=int(self.current_project_id.value) if self.current_project_id else None,
            )
    except Exception:
        pass  # 静默失败，不影响对话
```

**效果**: 刷新页面后，`_auto_init` 或 `_on_node_select` 调用 `load_conversation()` 恢复上次对话。

### 3.4 记忆注入 Prompt

文件: `learning_ext/memory/injector.py`

```python
def build_user_context(user_id: str, node: KnowledgeNode | None = None) -> str:
    """构建注入到 LLM prompt 中的用户上下文。

    顺序查询:
    1. profile (学习背景、技能水平)
    2. preference (学习风格偏好)
    3. error_pattern (最近薄弱项)
    4. conversation_state (上次对话进度)
    """
    parts = []

    # Profile
    with Session(engine) as s:
        profile = MemoryStore.get(s, user_id, "profile", "summary")
        if profile:
            parts.append(f"【学习者背景】{profile.value}")

    # Preference
    pref = MemoryStore.get(s, user_id, "preference", "learning_style")
    if pref:
        parts.append(f"【学习偏好】{pref.value}")

    # Error patterns (from recent quiz attempts)
    weak = _extract_weak_patterns(user_id, node)
    if weak:
        parts.append(f"【常见错误】{weak}")

    # Conversation state (for Feynman/Socratic resume)
    conv_state = _get_conversation_state(user_id, node)
    if conv_state:
        parts.append(f"【对话进度】{conv_state}")

    return "\n".join(parts) if parts else ""
```

### Phase 1 交付物清单
- [x] `learning_ext/memory/__init__.py`
- [x] `learning_ext/memory/store.py` — 结构化记忆 CRUD
- [x] `learning_ext/memory/injector.py` — prompt 注入
- [x] `learning_ext/db/models.py` — 追加 2 个新表
- [x] `learning_ext/bootstrap.py` — 注册新表的 migration
- [x] `learning_ext/pages/study_workbench.py` — 对话持久化 + 恢复
- [x] `learning_ext/feynman/service.py` — Feynman 对话持久化 + 恢复

---

## 四、Phase 2: 行为记忆提取

**目标**: 从用户的实际学习行为中自动提取记忆，不需要用户手动设置。

### 4.1 Extractor 实现

文件: `learning_ext/memory/extractor.py`

```python
"""从学习行为中自动提取记忆并写入 MemoryStore。"""

class MemoryExtractor:
    """在关键学习事件后触发记忆提取。"""

    @staticmethod
    def on_quiz_result(session: Session, user_id: str, attempt: QuizAttempt, question: QuizQuestion):
        """答错时记录错误模式。"""
        if not attempt.is_correct:
            # 提取错误关键词: "混淆了X和Y"、"忘记考虑Z"
            pattern = MemoryExtractor._analyze_error(question.stem, attempt.user_answer, attempt.feedback)
            if pattern:
                MemoryStore.upsert(
                    session, user_id, "error_pattern",
                    f"{question.node_id or 'global'}_{pattern['type']}",
                    json.dumps(pattern, ensure_ascii=False),
                )

    @staticmethod
    def on_mastery_change(session: Session, user_id: str, node: KnowledgeNode, old_mastery: float, new_mastery: float):
        """掌握度显著变化时记录。"""
        if new_mastery < 0.3 and old_mastery > 0.5:
            # 大幅下降 → 标记为持续薄弱
            MemoryStore.upsert(
                session, user_id, "behavior",
                "persistent_weakness",
                json.dumps({"node_code": node.code, "node_title": node.title, "mastery": new_mastery}),
            )

    @staticmethod
    def on_feynman_complete(session: Session, user_id: str, node: KnowledgeNode, history: list[dict]):
        """Feynman 对话结束后，让 LLM 总结用户理解程度。"""
        summary = MemoryExtractor._summarize_feynman(node.title, history)
        MemoryStore.upsert(
            session, user_id, "conversation_state",
            f"feynman_{node.id}",
            json.dumps(summary, ensure_ascii=False),
        )

    @staticmethod
    def _analyze_error(stem: str, user_answer: str, feedback: str) -> dict | None:
        """用 LLM 分析错误原因。"""
        # 调用 chat_json 让 LLM 分类错误类型
        prompt = f"""分析这个答题错误，归类错误类型并给出简短描述。
题目: {stem[:200]}
用户答案: {user_answer[:200]}
AI反馈: {feedback[:200]}

返回 JSON: {{"type": "概念混淆|计算错误|粗心|知识盲区|表述不清", "description": "一句话描述"}}"""
        result = chat_json(prompt, system="你是教育数据分析专家...")
        return result if isinstance(result, dict) else None

    @staticmethod
    def _summarize_feynman(node_title: str, history: list[dict]) -> dict:
        """总结费曼对话的理解状态。"""
        prompt = f"""总结以下费曼对话，评估用户对「{node_title}」的理解程度。
对话: {''.join(f'{h["role"]}: {h["content"]}' for h in history[-10:])}

返回 JSON: {{"understanding_level": "表面|基本|深入", "gaps": ["未理解的点1"], "ready_for_quiz": true/false}}"""
        return chat_json(prompt, system="你是教学评估专家...")
```

### 4.2 挂载点

| 事件 | 挂载位置 | 提取的记忆 |
|------|---------|-----------|
| 答错一道题 | `quiz/service.py::grade_answer()` | error_pattern |
| 掌握度显著下降 | `progress/service.py::update_mastery()` | persistent_weakness |
| Feynman 对话结束 | `feynman/service.py` (完成后回调) | conversation_state |
| 用户保存笔记 | `notes/service.py::save_note()` | 可选: 让 LLM 从笔记中提取关键理解 |
| 完成一个节点 | `progress/study.py::set_node_status(mastered)` | behavior: completed_topics |

### Phase 2 交付物清单
- [x] `learning_ext/memory/extractor.py`
- [x] 各 service 文件的挂载点 patch
- [x] `learning_ext/memory/__init__.py` 导出公共接口

---

## 五、Phase 3: Mem0 集成（语义记忆 + 跨项目关联）

**目标**: 引入 Mem0 提供语义搜索能力，实现跨项目知识关联。

### 5.1 为什么需要 Mem0？

SQLite 结构化表擅长精确查询（`WHERE category='profile' AND key='learning_style'`），但无法回答：
- "用户之前学过 RNN，现在学 Transformer，有什么可以关联的？"
- "用户经常在哪里犯错？"（需要语义匹配，不是精确 key 匹配）
- "根据用户的历史，推荐什么学习内容？"

Mem0 提供 embedding + 向量搜索，恰好补上这块。

### 5.2 存储后端选择

**方案 A: Mem0 + ChromaDB（推荐初期）**
```bash
pip install mem0ai chromadb
```
- ChromaDB 内嵌，零外部依赖
- Mem0 默认支持，开箱即用
- 数据存在本地文件，符合项目便携性要求

**方案 B: Mem0 + SQLite-VSS（长期）**
```bash
pip install mem0ai vss  # SQLite vector similarity search
```
- 完全零额外进程
- 但 VSS 插件兼容性需验证

**决定**: Phase 3 先走方案 A，等验证有效后再评估方案 B。

### 5.3 Client 封装

文件: `learning_ext/memory/mem0_client.py`

```python
"""Mem0 API 封装 — 使用项目已有的 embedding + LLM 配置。"""

class Mem0Client:
    """Mem0 客户端，包装 add/get/search/update/history。"""

    def __init__(self):
        # 复用 kotaemon 的 embedding 配置
        self._client = None  # lazy init

    def _ensure_client(self):
        if self._client is None:
            try:
                import mem0
                from learning_ext.llm.client import _load_config

                cfg = _load_config()
                self._client = mem0.Memory(
                    user_id="system",  # mem0 内部 user_id 映射到我们的 user_id
                    config={
                        "llm": {
                            "provider": "openai_completions",
                            "config": {
                                "model": cfg["chat_model"],
                                "api_key": cfg["api_key"],
                                "base_url": cfg["base_url"],
                                "max_tokens": 2000,
                            },
                        },
                        "embedder": {
                            "provider": "openai_embeddings",
                            "config": {
                                "model": cfg["embed_model"] or "text-embedding-3-small",
                                "api_key": cfg["api_key"],
                                "base_url": cfg["base_url"],
                            },
                        },
                        "vector_store": {
                            "provider": "chroma",
                            "config": {
                                "collection_name": "learn_everything_memories",
                                "dir": os.path.join(
                                    Path(__file__).parent.parent.parent,
                                    ".mem0_data"
                                ),
                                "overwrite": False,
                            },
                        },
                    },
                )
            except ImportError:
                self._client = _NullMem0Client()  # 降级

    def add(self, user_id: str, messages: list[dict], partial: bool = False) -> list[str]:
        """添加记忆。partial=True 表示增量更新（不删除旧记忆）。"""
        self._ensure_client()
        return self._client.add(messages, user_id=user_id, partial=partial)

    def get_all(self, user_id: str) -> list[dict]:
        """获取用户所有记忆。"""
        self._ensure_client()
        return self._client.get_all(user_id=user_id)

    def search(self, query: str, user_id: str, limit: int = 5) -> list[dict]:
        """语义搜索记忆。"""
        self._ensure_client()
        return self._client.search(query, user_id=user_id, limit=limit)

    def update(self, memory_id: str, data: dict) -> None:
        """更新单条记忆。"""
        self._ensure_client()
        self._client.update(memory_id, data)

    def history(self, user_id: str) -> list[dict]:
        """获取记忆变更历史。"""
        self._ensure_client()
        return self._client.history(user_id=user_id)
```

### 5.4 记忆写入时机

Mem0 适合存**非结构化、需要语义检索**的记忆：

| 时机 | 写入内容 | 目的 |
|------|---------|------|
| 每次对话结束 | 对话摘要（非敏感内容） | 下次对话时注入相关上下文 |
| 完成一个节点 | 学到的关键概念总结 | 跨项目知识关联 |
| 测验全通过 | 已掌握的知识点列表 | 出题时避免重复 |
| Feynman 对话结束 | 用户理解程度的自然语言描述 | 苏格拉底式引导的连续性 |
| 用户主动设置偏好 | 学习偏好、时间安排 | 个性化教学 |

### Phase 3 交付物清单
- [x] `learning_ext/memory/mem0_client.py`
- [x] `learning_ext/memory/agent.py` — 高级记忆操作（自动提取+写入）
- [x] 依赖声明 (`pyproject.toml` / `requirements.txt` 中 `mem0ai` 和 `chromadb` 标记为 optional)

---

## 六、Prompt 增强策略

### 6.1 教学内容生成增强

文件: `learning_ext/progress/study.py::generate_node_summary()`

```python
def generate_node_summary(node, project_topic, *, learning_goal="", environment_context="", model_name=None):
    # 新增: 获取用户记忆
    user_id = _current_user_id()  # 从 Gradio context 获取
    user_context = build_user_context(user_id, node)

    prompt = f"""你正在为一门「{project_topic}」的课程编写第 {node.code} 节课的完整教学内容。

{'【学习者画像】\n' + user_context if user_context else ''}

# 输出要求...
"""
    return chat(prompt, system=..., model_name=model_name)
```

**效果**: 如果知道用户是视频学习者而非文本学习者，AI 会在内容中多给类比和图示描述；如果知道用户有 Python 基础，就跳过基础语法讲解。

### 6.2 助教对话增强

`learning_ext/pages/study_workbench.py::_chat_send()`

```python
def _chat_send(self, message, node_id, history):
    # ... 现有逻辑 ...
    user_ctx = build_user_context(self._app.user_id.value, node)
    ctx = f"【用户画像】{user_ctx}\n【当前知识点】...\n"
    reply = chat(ctx, system="你是了解学习者背景的智能助教...", temperature=0.4)
```

### 6.3 测验出题增强

`learning_ext/quiz/service.py::generate_quiz()`

```python
def generate_quiz(session, user_id, node_ids, ...):
    # 获取用户的错误模式
    with Session(engine) as s:
        errors = MemoryStore.list_by_category(s, user_id, "error_pattern")
    error_context = "\n".join(e.value for e in errors) if errors else ""

    prompt = f"""请为以下知识点出测验题。
【用户常见错误】{error_context}
请针对用户的薄弱环节出题，避免重复他已经掌握的简单内容。
..."""
```

### 6.4 Feynman/Socratic 对话恢复

`learning_ext/feynman/service.py`

```python
def feynman_chat(..., node_id=None, user_id=None):
    # 恢复之前的对话进度
    if node_id and user_id:
        with Session(engine) as s:
            session = MemoryStore.load_conversation(s, user_id, "feynman", node_id)
            if session:
                prev_state = json.loads(session.value)
                # 注入到 system prompt: "用户之前已经理解了 XX，接下来讨论 YY"
```

---

## 七、Migration 策略

### 7.1 零停机迁移计划

| 阶段 | 操作 | 风险 |
|------|------|------|
| **Stage 0** | 添加 `UserMemory` 和 `ConversationSession` 表到 `models.py` | 零风险 — 只是新表，不影响现有查询 |
| **Stage 1** | 部署 `memory/store.py`，修改 `_chat_send` 增加持久化 | 低风险 — 持久化失败静默忽略 |
| **Stage 2** | 部署 `memory/injector.py`，在助教对话中注入用户画像 | 低风险 — 无记忆时返回空字符串，行为不变 |
| **Stage 3** | 部署 `memory/extractor.py`，在 quiz/feysnman 完成后提取记忆 | 中风险 — LLM 调用失败不影响主流程 |
| **Stage 4** | 部署 `memory/mem0_client.py`，作为可选增强 | 零风险 — `pip install mem0ai` 后才可用，缺失则降级 |

### 7.2 现有数据迁移

`learning_ext/bootstrap.py::_ensure_sqlite_columns()` 中添加：

```python
def _migrate_existing_data() -> None:
    """将现有 LearningProject.background 迁移为 profile 记忆。"""
    from sqlmodel import text
    with engine.begin() as conn:
        # 检查是否已迁移
        result = conn.execute(text("SELECT COUNT(*) FROM le_user_memory"))
        if result.scalar() > 0:
            return  # 已迁移过

        # 从所有项目的 background + goal 字段提取初始 profile
        projects = conn.execute(text("SELECT id, user_id, background, goal FROM le_project")).mappings().all()
        for p in projects:
            background = (p["background"] or "").strip()
            goal = (p["goal"] or "").strip()
            if background or goal:
                conn.execute(
                    text("""INSERT INTO le_user_memory (user_id, category, key, value, confidence)
                            VALUES (:uid, 'profile', 'summary', :val, 0.5)"""),
                    {
                        "uid": p["user_id"],
                        "val": json.dumps({"background": background, "goal": goal}, ensure_ascii=False),
                    },
                )
```

### 7.3 回滚方案

- 结构化记忆表 (`le_user_memory`, `le_conversation_session`) 删除不影响任何现有功能
- Mem0 数据存储在 `.mem0_data/` 目录，删除即可
- 所有 memory 操作都有 try/except 保护，失败时静默降级

---

## 八、Multi-user 适配

当前 `ktem.app.BasePage.user_id` 是 `gr.State("default")`。Mem0 集成时需要：

1. **获取真实 user_id**: `self._app.user_id.value` (Gradio State 的值)
2. **所有 memory 操作传入 user_id**: `MemoryStore.get(s, user_id, ...)`
3. **Mem0 user_id 映射**: 每个用户对应一个 Mem0 user_id，天然支持多用户隔离

```python
# 在 page 基类中添加 helper
class BasePage:
    @property
    def current_user_id(self) -> str:
        return getattr(self._app, "user_id", None) and self._app.user_id.value or "default"
```

---

## 九、文件清单

```
learning_ext/
├── memory/                     # [NEW] 记忆层模块
│   ├── __init__.py             # 导出 MemoryStore, MemoryExtractor, Mem0Client
│   ├── store.py                # [NEW] 结构化记忆 CRUD (SQLite)
│   ├── injector.py             # [NEW] 将记忆注入 prompt
│   ├── extractor.py            # [NEW] 从学习行为提取记忆
│   ├── mem0_client.py          # [NEW] Mem0 API 封装
│   └── agent.py                # [NEW] 高级记忆操作 (自动提取+写入+关联)
├── db/
│   └── models.py               # [MODIFY] 追加 UserMemory, ConversationSession
├── bootstrap.py                # [MODIFY] 注册新表 + 数据迁移
├── pages/
│   └── study_workbench.py      # [MODIFY] 对话持久化 + 恢复 + 记忆注入
├── feynman/
│   └── service.py              # [MODIFY] Feynman 对话持久化 + 恢复
├── quiz/
│   └── service.py              # [MODIFY] 出题时注入错误模式
├── progress/
│   ├── service.py              # [MODIFY] mastery 变化时提取记忆
│   └── study.py                # [MODIFY] 教学内容生成注入用户画像
└── notes/
    └── service.py              # [MODIFY] 可选: 从笔记提取记忆
```

---

## 十、优先级排序

| 优先级 | 内容 | 工作量 | 价值 | 依赖 |
|--------|------|--------|------|------|
| P0 | `store.py` + `UserMemory`/`ConversationSession` 表 | 0.5d | 高 | 无 |
| P0 | 对话持久化/恢复 (`study_workbench.py`) | 0.5d | 高 | P0-store |
| P1 | `injector.py` + 助教对话注入用户画像 | 0.5d | 高 | P0-store |
| P1 | Feynman 对话恢复 | 0.5d | 中高 | P0-store |
| P2 | `extractor.py` + quiz 错误模式提取 | 1d | 中 | P0-store |
| P2 | `mem0_client.py` + ChromaDB 集成 | 1d | 中 | 无 (optional) |
| P3 | Mem0 语义搜索注入 prompt | 0.5d | 中 | P2-mem0 |
| P3 | 跨项目知识关联 | 1d | 中低 | P2-mem0 + P2-extractor |

**预计总工作量**: 5-6 人天（单人开发）

---

## 十一、与 FSRS 的关系

| 维度 | FSRS | Agent Memory |
|------|------|-------------|
| 目的 | 优化卡片复习间隔 | 理解学习者、个性化教学 |
| 数据 | stability/difficulty 数值 | 自然语言描述 + 结构化记录 |
| 粒度 | Card-level | User-level + Node-level |
| 存储 | `le_card` / `le_reviewlog` | `le_user_memory` + Mem0 vector store |
| 关系 | **互补，不冲突** | FSRS 管"什么时候复习"，Memory 管"怎么教更好" |

---

## 十二、风险与缓解

| 风险 | 影响 | 缓解 |
|------|------|------|
| Mem0 库不稳定/更新破坏 API | 记忆功能失效 | 封装层隔离，降级为无记忆模式 |
| ChromaDB 数据膨胀 | 磁盘占用增长 | 定期清理低 confidence 记忆，限制每用户 N 条 |
| LLM 提取记忆成本高 | API 费用增加 | 仅在关键事件提取，不逐条提取；可配置开关 |
| 隐私顾虑 | 用户数据泄露 | 记忆存储在本地 SQLite/ChromaDB，不上云 |
| 与 Kotaemon 升级冲突 | 升级后 user_id 机制变化 | 通过 `self._app.user_id` 间接访问，不硬编码 |
