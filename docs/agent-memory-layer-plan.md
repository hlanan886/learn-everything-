# Agent 记忆层融合方案

## 1. 背景与问题

### 1.1 现状

本项目已有一个完善的**用户记忆系统**（FSRS v6），帮助学习者记住知识点。但 **Agent 本身没有任何记忆能力**——每次对话、每次刷新页面都是"失忆"状态。

具体表现：
- 用户 ID 硬编码为 `"default"`，无法区分不同用户
- 对话历史仅存于 Gradio `gr.State` 中，刷新页面即丢失
- 各 LearningProject 之间完全隔离，无知识迁移
- Agent 不记得用户的学习偏好、错误模式、历史行为

### 1.2 问题影响

| 问题 | 影响 |
|---|---|
| 无用户识别 | 多用户场景下数据混乱，无法个性化 |
| 对话丢失 | 费曼/Socratic 讨论中断后需重新开始，学习流断裂 |
| 无跨项目关联 | 学完 RNN 后学 Transformer 时不会自动关联 |
| 无行为记忆 | 反复错的题型不会被记录，下次出题无针对性 |

---

## 2. 解决方案

### 2.1 整体架构

```
┌──────────────────────────────────────────────────────┐
│                  Gradio UI Pages                      │
│  StudyWorkbench | Quiz | Review | Feynman | Dashboard │
└────────────────┬─────────────────────────────────────┘
                 │ user_id (从 ktem session 获取)
                 ▼
┌──────────────────────────────────────────────────────┐
│              Memory Service Layer                     │
│                                                       │
│  ┌────────────────┐   ┌──────────────────────────┐   │
│  │ Conversation   │   │  Long-term Memory        │   │
│  │ Persistence    │   │  (SQLite + LLM 提取)      │   │
│  │ le_conversation_*│  │  le_memory               │   │
│  │ 表              │   │  category: profile/error │   │
│  │                │   │  /preference/cross_project│   │
│  └────────────────┘   └──────────────────────────┘   │
│                                                       │
│  ┌──────────────────────────────────────────────┐    │
│  │  MemoryProvider 抽象接口                      │    │
│  │  ├── SQLiteMemoryProvider (当前实现)          │    │
│  │  └── Mem0Provider (未来可选切换)              │    │
│  └──────────────────────────────────────────────┘    │
└────────────────┬─────────────────────────────────────┘
                 │ 检索结果注入 prompt
                 ▼
┌──────────────────────────────────────────────────────┐
│           learning_ext/llm/client.py (现有)           │
└──────────────────────────────────────────────────────┘
```

### 2.2 核心原则

1. **不引入外部向量数据库**：复用现有 SQLite，保持轻量
2. **与 FSRS 完全独立互补**：FSRS 管"何时复习"，Memory 管"怎么教更好"
3. **抽象接口设计**：`MemoryProvider` 抽象，未来可无缝切换到 Mem0 SDK
4. **渐进式实施**：按 ROI 排序，先做最高价值、最低风险的改进

---

## 3. 数据模型变更

### 3.1 新增 3 张表

#### 3.1.1 le_conversation_session — 对话会话

| 字段 | 类型 | 说明 |
|---|---|---|
| id | PK | |
| user_id | str, index | 用户维度 |
| project_id | int, FK | 关联项目 |
| node_id | int, FK, nullable | 关联知识点 |
| mode | str | "chat"/"feynman"/"socrates" |
| title | str | 对话主题摘要 |
| created_at | datetime | |
| updated_at | datetime | |

#### 3.1.2 le_conversation_message — 对话消息

| 字段 | 类型 | 说明 |
|---|---|---|
| id | PK | |
| session_id | int, FK | |
| role | str | "user"/"assistant"/"system" |
| content | str | |
| order | int | 同 session 内排序 |
| created_at | datetime | |

#### 3.1.3 le_memory — 长期记忆

| 字段 | 类型 | 说明 |
|---|---|---|
| id | PK | |
| user_id | str, index | 用户维度 |
| category | str, index | profile/error_pattern/preference/cross_project/conversation_state |
| source | str | "extractor"/"manual"/"inferred" |
| content | str | 记忆文本 |
| metadata | str | JSON: {"project_id": N, "node_ids": [], "confidence": 0.85} |
| last_seen_at | datetime | 最后出现时间 |
| seen_count | int | 出现次数（用于置信度/去重） |
| created_at | datetime | |
| updated_at | datetime | |

### 3.2 修改现有模型

- `Card`, `ReviewLog`, `Quiz`, `QuizAttempt`, `ProgressRecord`, `DailyReport` 的 `user_id="default"` → 改为传入真实 user_id
- `NodeNote.user_id` 默认值 `"default"` → 改为空或传入

---

## 4. 文件结构

```
learning_ext/
├── memory/                        # [NEW] 记忆模块
│   ├── __init__.py                # 导出 MemoryService, ConversationService
│   ├── provider.py                # MemoryProvider 抽象 + SQLiteMemoryProvider
│   ├── service.py                 # MemoryService — CRUD + 检索 + 注入
│   ├── extractor.py               # extract_memories_from_turn — LLM 提取
│   ├── conversation.py            # 对话持久化服务
│   └── prompts.py                 # 提取 prompt / 注入 prompt 模板
├── db/
│   └── models.py                  # [MODIFY] 新增 3 张表
├── bootstrap.py                   # [MODIFY] 初始化 memory 表
├── pages/
│   ├── study_workbench.py         # [MODIFY] 注入记忆 + 恢复对话历史
│   ├── review.py                  # [MODIFY] user_id 替换
│   └── dashboard.py               # [MODIFY] 记忆管理 UI
├── feynman/
│   └── service.py                 # [MODIFY] 加载记忆上下文
├── quiz/
│   └── service.py                 # [MODIFY] 出题时注入错误模式
├── progress/
│   └── service.py                 # [MODIFY] update_mastery 传入 user_id
└── project_ops.py                 # [MODIFY] 删除项目时级联清理记忆
```

---

## 5. 实施顺序（按 ROI 排序）

### Phase P0 — 提取真实 user_id（~1h）

**目标**：所有后续功能的基础，把 `"default"` 替换为真实 user_id。

**改动范围**：
- `pages/study_workbench.py`: 从 `self._app.user_id` 或 ktem session 获取
- `pages/review.py`: `_load_next()` / `_review()` 用真实 user_id
- `fsrs_review/service.py`: review_card / get_due_cards 去掉 `user_id="default"` 默认值
- `quiz/service.py`: generate_quiz / grade_answer 同理
- `progress/service.py`: update_mastery 中 ProgressRecord.user_id 传参
- `notes/service.py`: save_note 已有 user_id 参数，确认传递正确
- **保留向后兼容**：函数签名仍带 `user_id="default"` 默认值，逐步替换调用方

**为什么这么改**：
- 当前所有 user_id 硬编码为 `"default"`，无法区分不同用户
- 多用户场景下数据混乱，无法个性化
- 这是所有后续功能的基础，必须先解决

**改进的好处**：
- 支持多用户数据隔离
- 为个性化推荐奠定基础
- 无需修改数据库结构，仅替换字符串

**后续优化方向**：
- 接入 ktem 的用户认证系统，自动获取登录用户 ID
- 支持匿名访客模式（生成临时 user_id）
- 用户 ID 映射到用户画像表

### Phase P1 — 对话持久化（~2h）

**目标**：解决最痛的"刷新页面对话丢失"问题，立竿见影。

**新建**：`memory/conversation.py`
```python
def create_session(user_id, mode, project_id, node_id, title) -> ConversationSession
def add_message(session_id, role, content) -> ConversationMessage
def get_messages(session_id, limit=50) -> list[ConversationMessage]
def list_sessions(user_id, project_id=None, mode=None) -> list[ConversationSession]
def resume_session(session_id) -> list[dict]  # [{"role":"...", "content":"..."}]
```

**集成点**：
- `study_workbench.py` 的 `_auto_init()`: 加载节点时查询最近 chat session，恢复 `_chat_history`
- `_chat_send()`: 每次成功回复后写 DB（后台线程，不阻塞 UI）
- `feynman/service.py`: `feynman_chat()` / `socrates_chat()` 接受 `session_id` 参数

**为什么这么改**：
- 当前 `_chat_history = gr.State([])` 仅存 Gradio 内存，刷新即丢
- 费曼/Socratic 讨论中断后需重新开始，学习流断裂
- 用户无法回顾历史对话内容

**改进的好处**：
- 对话历史跨页面刷新可恢复
- 支持对话分页加载（最近 100 条内存 + DB 存储旧消息）
- 为 AI 分析对话模式提供数据基础

**后续优化方向**：
- 对话摘要生成（自动提取对话要点）
- 对话搜索功能（按关键词查找历史对话）
- 对话导出功能（Markdown/PDF 格式）

### Phase P2 — 长期记忆 + LLM 提取器 + Prompt 注入（~4h）

**目标**：Agent 开始真正"记住"用户特点。

**新建**：`memory/provider.py` + `memory/service.py` + `memory/extractor.py` + `memory/prompts.py`

**MemoryProvider 抽象接口**：
```python
class MemoryProvider(ABC):
    def add(self, user_id: str, memories: list[dict]) -> None
    def get(self, user_id: str, search_query: str = None, limit: int = 10) -> list[dict]
    def search(self, user_id: str, query: str, limit: int = 5) -> list[dict]
    def update(self, user_id: str, memory_id: int, content: str) -> None
    def history(self, user_id: str, memory_id: int) -> list[dict]
    def delete(self, user_id: str, memory_id: int) -> None
```

当前由 `SQLiteMemoryProvider` 实现。未来可加 `Mem0Provider`。

**记忆提取器**（后台异步，非每轮对话都做）：
```python
def extract_memories_from_turn(user_id, project_id, node_id, user_msg, assistant_msg) -> list[Memory]
```
- 用 LLM 分析对话，提取结构化记忆片段
- 触发时机：Feynman 结束、Quiz 完成、关键交互后
- 每次只分析最近 2-3 轮，不扫描全部历史

**记忆注入**：
```python
def build_memory_context(user_id, project_id=None, node_id=None) -> str
```
- 在 `_chat_send()` / `generate_quiz()` / `feynman_chat()` 调用前注入
- system prompt 追加记忆上下文

**具体集成点**：

| 场景 | 注入内容 | 文件 |
|---|---|---|
| AI 助教对话 | error_pattern + profile | `pages/study_workbench.py` |
| 费曼对话 | 用户之前的理解漏洞 | `feynman/service.py` |
| 出题 | 薄弱题型 + 常错概念 | `quiz/service.py` |
| 生成教学内容 | 学习风格 + 前置知识 | `progress/study.py` |

**为什么这么改**：
- 当前 Agent 每次对话都从零开始，无法利用历史经验
- 用户反复错的题型不会被记录，下次出题无针对性
- 各 LearningProject 之间完全隔离，无知识迁移

**改进的好处**：
- Agent 能记住用户的学习偏好、错误模式、历史行为
- 跨项目知识关联，避免重复教学
- 个性化教学内容，提升学习效率

**后续优化方向**：
- 引入 Mem0 SDK 替代自研 extractor
- 增加向量搜索支持（ChromaDB/pgvector）
- 实现记忆冲突检测和自动合并

### Phase P3 — Dashboard 记忆管理 UI（~2h）

**目标**：让用户看到并管理 AI 记住的东西。

**Dashboard Tab 新增区块**：
```
🧠 我的学习画像
  👤 背景：中级开发者，偏视觉学习
  ⚠️ 薄弱：backpropagation 推导
  ⭐ 偏好：先给直觉解释，再深入数学
  🔗 关联：RNN → Transformer
  [编辑] [删除] [重新提取]
```

**为什么这么改**：
- 当前用户无法看到 Agent 记住了什么
- 缺乏对用户画像的可见性和可控性
- 用户无法纠正 Agent 的错误记忆

**改进的好处**：
- 用户可以看到 Agent 记住的所有信息
- 支持手动编辑/删除/忽略记忆
- 增强用户对 AI 的信任感

**后续优化方向**：
- 记忆时效性管理（自动过期旧记忆）→ 加 `expires_at` 字段，定期清理
- ~~记忆共享功能~~ → ❌ 砍掉（隐私数据，无实际场景）

### Phase P4 — 跨项目知识连接（~3h）

**目标**：检测新知识与已有项目的关联。

- 在 `extract_memories_from_turn()` 中检测跨项目概念重叠
- Dashboard 展示跨项目知识图谱
- 教学时主动引用之前经历

**为什么这么改**：
- 当前各 LearningProject 之间完全隔离
- 用户在不同项目中重复学习相同概念
- 无法利用已有知识加速新学习

**改进的好处**：
- 自动关联跨项目知识点
- 减少重复学习，提升效率
- 构建个人知识图谱

**后续优化方向**：
- 知识图谱可视化（DAG 展示）
- 自动推荐相关项目
- 跨项目学习路径规划

### Phase P5 — 可选：切换到 Mem0 SDK（~2h）

当自研 memory 够用后，只需实现 `Mem0Provider(MemoryProvider)` 接口即可切换，其余代码零改动。

**为什么这么设计**：
- 保持架构灵活性，避免 vendor lock-in
- 自研实现足够满足当前需求
- 未来可随时升级到更强大的 Mem0 SDK

---

## 6. 关键设计决策

### Q1: 为什么不用 Mem0 Cloud？

A: 项目约束要求最小依赖。Mem0 OSS 同样需要 embedding model + vector store，我们已经有 LLM client，embedding 可直接复用。自研 extractor 用 LLM chat 完成，不需要额外 SDK。

### Q2: 记忆提取会不会太耗 token？

A: 不会。提取不是每轮对话都做，而是：
- 后台异步执行（对话结束后 30 秒）
- 只在关键交互后触发（Feynman 结束、Quiz 完成、项目里程碑）
- 每次只分析最近 2-3 轮对话，不扫描全部历史

### Q3: 会不会出现记忆漂移（AI 记住错误信息）？

A: 三层防护：
1. **置信度机制**：LLM 提取时附带 confidence，低置信度不自动注入
2. **用户可控**：Phase P3 提供 UI 让用户查看/编辑/删除记忆
3. **过期衰减**：seen_count 低的记忆在检索时权重降低

### Q4: 与 FSRS 的关系？

A: 互补而非替代：
- **FSRS**：记忆卡片的时间调度（何时复习）
- **Memory Layer**：学习者的画像和行为模式（怎么教更好）
两者数据存储在不同表，互不影响。

---

## 7. 验证方式

1. **P0**: 重启后所有 user_id 不再显示 "default"，多用户数据隔离
2. **P1**: 刷新工作台页面 → 对话历史自动恢复；关闭页面重新打开 → Feynman 对话接着上次继续
3. **P2**: 连续几次在 quiz 答错同一类题 → Agent 下次出题自动针对该薄弱点
4. **P3**: Dashboard 能看到 Agent 记住的所有信息，可手动编辑/删除
5. **P4**: 第二个项目学到相关概念时，Agent 提示"你之前在 X 项目学过..."

---

## 10. 可行性验证与修正

### 10.1 逐项验证结果

| 设计点 | 可行性 | 说明 |
|---|---|---|
| P0: 从 `self._app.user_id` 获取真实 user_id | ⚠️ 有条件可行 | ktem 未启用用户管理时，`user_id` 永远是 `"default"`。改 user_id 的前提是确认环境是否启用了登录功能 |
| P1: 对话持久化（gr.State → DB） | ✅ 完全可行 | SQLModel 建表无问题；generator 函数中需用 `threading.Thread` 后台写 DB，不阻塞 UI |
| P2: MemoryProvider 抽象接口 | ✅ 完全可行 | Python ABC 标准库支持，SQLiteMemoryProvider 实现简单 |
| P2: LLM 提取器（每轮对话后 30s 异步提取） | ❌ 不可行 | `_chat_send()` 是 Gradio generator 函数，靠 yield 逐步更新 UI。generator 的 yield 之间无法安全挂 timer，原因：1）LLM 生成时间不确定（简单回复几秒，复杂内容可能几十秒），timer 可能在 LLM 还没返回时就触发；2）timer 回调在新线程中执行，SQLAlchemy Session 非线程安全，无法直接使用；3）用户可能关闭页面、连续发消息，timer 无法感知这些边界情况，导致重复提取或提取不完整数据。详见下方[修正 2](#修正-2-p2---记忆提取时机)。 |
| P2: Prompt 注入 | ✅ 完全可行 | 在构建 prompt 前查 MemoryService，拼入 system prompt 即可 |
| P3: Dashboard 记忆管理 UI | ✅ 完全可行 | Gradio 渲染 Markdown/表格/按钮都是标准功能 |
| P4: 自动跨项目概念重叠检测 | ⚠️ 效果存疑 | 纯关键词匹配精度低，LLM 判断太耗 token。建议降级为"用户手动标记关联 + 关键词提示" |
| P5: 切换到 Mem0 SDK | ✅ 完全可行 | 只要 MemoryProvider 接口设计好，切换只是实现层的事 |

### 10.2 方案修正

#### 修正 1：P0 — user_id 改造的前提条件

**原方案**：直接从 `self._app.user_id` 替换所有 `"default"`。

**修正**：
- 先确认 ktem 是否启用了用户管理（`f_user_management=True`）
- 如果未启用，P0 仅做代码层面的参数传递改造，实际值仍是 `"default"`
- 启用用户管理后，`self._app.user_id` 会自动变为真实用户 ID（int），无需额外改动
- **不影响后续开发**：代码改完后，无论是否启用登录都能正常工作

#### 修正 2：P2 — 记忆提取时机

**原方案**：对话结束后 30 秒后台异步提取。

**修正**：
- 改为在**关键交互节点**触发提取，而非每轮对话
- 触发点 1：用户点击"完成费曼讨论"按钮时
- 触发点 2：Quiz 提交全部答案后
- 触发点 3：用户主动要求"总结一下我们刚才聊的"
- 每次只分析最近 2-3 轮对话，控制 token 消耗
- 提取失败不阻塞主流程（静默忽略）

#### 修正 3：P4 — 跨项目知识连接降级

**原方案**：自动检测跨项目概念重叠。

**修正**：
- Phase 1（P2 完成后立即做）：**手动标记关联**。用户在 Dashboard 可手动将两个项目的知识点关联
- Phase 2（积累数据后）：**关键词提示**。基于 node title/description 的关键词重叠度给出"你可能学过相关概念"的提示
- Phase 3（可选）：**LLM 语义匹配**。当用户量增大、token 预算充足时再考虑

### 10.3 工作量修正

| 阶段 | 原估算 | 修正后 | 原因 |
|---|---|---|---|
| P0 | ~1h | ~1h | 不变，但需先确认环境配置 |
| P1 | ~2h | ~2.5h | 增加 generator 适配和后台线程写入 |
| P2 | ~4h | ~5h | 提取时机从 timer 改为事件驱动，需 UI 配合 |
| P3 | ~2h | ~2h | 不变 |
| P4 | ~3h | ~1.5h（Phase 1）+ ~3h（Phase 3） | 降级为手动标记 + 关键词提示 |
| **总计** | **~17h** | **~12h（Phase 1）+ ~3h（Phase 3）** | 分两期交付 |

### 10.4 技术风险汇总

| 风险 | 等级 | 缓解措施 |
|---|---|---|
| ktem 未启用用户管理 | 低 | 代码层面改造不影响功能，启用后自动生效 |
| Generator 函数中写 DB 阻塞 UI | 中 | 使用 `threading.Thread` 后台写入，超时 5s 静默丢弃 |
| LLM 提取器频繁调用导致 token 超支 | 中 | 限制触发频率（同 session 最多提取 1 次/小时） |
| SQLite 并发写入冲突 | 低 | 使用 WAL 模式 + 事务隔离 |
| 记忆漂移（AI 记住错误信息） | 中 | 置信度机制 + 用户可控 UI + 过期衰减 |

---

## 9. 总结

本方案通过引入 Agent 记忆层，解决了项目当前"Agent 失忆"的核心问题。设计遵循以下原则：

1. **渐进式实施**：按 ROI 排序，先做最高价值、最低风险的改进
2. **最小依赖**：复用现有 SQLite，不引入外部向量数据库
3. **抽象接口**：MemoryProvider 抽象，未来可无缝切换到 Mem0 SDK
4. **与 FSRS 互补**：FSRS 管"何时复习"，Memory 管"怎么教更好"

预计总工作量约 **12h（Phase 1）+ 3h（Phase 3）**，分两期交付核心功能。

详细可行性验证、方案修正和技术风险汇总见 [第 10 节](#10-可行性验证与修正)。
