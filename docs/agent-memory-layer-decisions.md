# Agent 记忆层融合方案

> 版本：v2.0 — 重新整理，按读者视角组织
> 整理日期：2026-07-24
> 状态：P0-P3 已定稿，P4 已砍掉

---

## 一、背景与目标

### 1.1 问题

项目有一个完善的**用户记忆系统**（FSRS v6），帮用户记住知识点。但 **Agent 本身没有任何记忆能力**——每次刷新页面就失忆。

具体表现：

| 问题 | 影响 |
|---|---|
| 用户 ID 硬编码为 `"default"` | 无法区分不同用户，多用户场景数据混乱 |
| 对话历史仅存 Gradio `gr.State` | 刷新页面 → 对话丢失，费曼讨论中断 |
| 各 LearningProject 之间完全隔离 | 学完 RNN 后学 Transformer 不会自动关联 |
| Agent 不记得用户特点 | 反复错的题型不会被记录，下次出题无针对性 |

### 1.2 目标

引入 Agent 记忆层，让 Agent 能跨会话记住用户特点。**与 FSRS 互补**：

- **FSRS**：管"用户何时会忘记这张卡片"（复习调度）
- **Memory Layer**：管"这个用户适合什么样的教学方式"（个性化教学）

### 1.3 核心原则

1. **最小依赖**：复用现有 SQLite，不引入外部向量数据库
2. **抽象接口**：`MemoryProvider` 抽象，未来可无缝切换到 Mem0 SDK
3. **渐进式实施**：按 ROI 排序，先做最高价值、最低风险的改进
4. **与 FSRS 独立**：两者存储在不同表，互不影响

---

## 二、整体架构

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

---

## 三、核心概念

### 3.1 记忆类型

| 类别 | 含义 | 例子 | 过期时间 |
|---|---|---|---|
| `profile` | 用户背景/技能水平 | "有 Python 基础" | 永不过期 |
| `error_pattern` | 错误模式/薄弱点 | "不擅长填空题" | 90 天 |
| `preference` | 学习偏好 | "喜欢先看直觉解释再深入数学" | 90 天 |
| `conversation_state` | 对话中断点 | "费曼讨论讲到 attention 机制" | 7 天 |

### 3.2 置信度评分

LLM 提取记忆时附带 confidence（0-1），代码负责加权合并：

| 规则 | 分值 | 例子 |
|---|---|---|
| 用户亲口说的 | 1.0 | "我学过 Python" |
| 直接推断 | 0.8 | 连续 3 次填空题答错 → "不擅长填空" |
| 推测性的 | 0.5 | 用户说"我不理解" → "可能基础薄弱" |
| 纯猜测 | 0.3 | 不要返回 |

合并公式：`new_confidence = (old_confidence + new_confidence) / 2`，`seen_count += 1`

### 3.3 记忆冲突处理

当新记忆与已有记忆矛盾时，让 LLM 判断关系：

| 关系 | 处理方式 | 例子 |
|---|---|---|
| 补充 | 两条都存 | "学过Python" + "也学过JavaScript" |
| 修正 | 更新旧记录 | "零基础" → "有Python基础" |
| 冲突 | 保留两条+标记待确认 | "喜欢视频" vs "喜欢文字" |
| 无关 | 直接存 | 关键词相似但说的不是同一件事 |

---

## 四、分阶段实施

### Phase P0 — 提取真实 user_id（~1h）

**做什么：** 把代码里硬编码的 `"default"` 替换为真实 user_id。

**为什么：** 所有后续功能的基础，多用户数据隔离的前提。

**怎么改：**

| 文件 | 改动 |
|---|---|
| `pages/study_workbench.py` | 从 `self._app.user_id` 获取 |
| `pages/review.py` | `_load_next()` / `_review()` 用真实 user_id |
| `fsrs_review/service.py` | review_card / get_due_cards 去掉默认值 |
| `quiz/service.py` | generate_quiz / grade_answer 同理 |
| `progress/service.py` | update_mastery 中 ProgressRecord.user_id 传参 |
| `notes/service.py` | save_note 已有 user_id 参数，确认传递正确 |

**边界条件：**
- 保留 `user_id="default"` 作为向后兼容默认值
- 如果 ktem 未启用用户管理，user_id 仍是 "default"，但代码改动不影响功能
- 启用用户管理后，`self._app.user_id` 会自动变为真实用户 ID

### Phase P1 — 对话持久化（~2.5h）

**做什么：** 让对话历史跨页面刷新可恢复。

**为什么：** 当前 `_chat_history = gr.State([])` 仅存内存，刷新即丢。费曼/Socratic 讨论中断后需重新开始，学习流断裂。

**数据模型（2 张新表）：**

| 表 | 作用 |
|---|---|
| `le_conversation_session` | 一个知识点一条会话记录（mode: chat/feynman/socrates） |
| `le_conversation_message` | 每条消息一行（role: user/assistant，order 排序） |

**流程：**

```
当前：gr.State([]) 存内存 → 刷新丢失
       ↓
改后：gr.State([]) 同步更新（UI 立即显示）
     + threading.Thread 写 DB（后台，不阻塞 UI）
       ↓
刷新页面：_auto_init() 查 DB → 恢复 gr.State([])
```

**核心实现：**

1. 新建 `memory/conversation.py`：提供 create_session / add_message / get_messages / resume_session
2. 改 `_chat_send()`：yield 完 final_history 后，开后台线程写 DB（超时 5s 丢弃）
3. 改 `_auto_init()`：加载节点时查 DB 恢复最近 chat session
4. 改 `feynman_chat()`：接受 session_id 参数，自动加载历史上下文

**改进的好处：**
- 刷新页面 → 对话历史还在
- 关浏览器重开 → 费曼讨论接着上次聊
- 为 AI 分析对话模式提供数据基础

**后续优化：**

| 功能 | 怎么做 | 工作量 |
|---|---|---|
| 对话摘要 | 新增函数，调 LLM 总结对话要点 | ~30min |
| 对话搜索 | 新增 SQL 查询，SQLite LIKE '%关键词%' | ~15min |
| 对话导出 | 新增函数生成 Markdown，浏览器自带打印 PDF | ~15min |

**纯新增函数，不改任何现有代码。**

### Phase P2 — 长期记忆 + LLM 提取器（~5h）

**做什么：** Agent 开始真正"记住"用户特点。

**为什么：** 当前 Agent 每次对话都从零开始，无法利用历史经验。用户反复错的题型不会被记录，下次出题无针对性。

**文件结构：**

```
memory/
├── provider.py    → MemoryProvider 抽象接口
├── service.py     → SQLiteMemoryProvider 实现 + CRUD + 检索 + 注入
├── extractor.py   → extract_memories_from_turn（LLM 提取逻辑）
└── prompts.py     → 提取 prompt / 注入 prompt 模板
```

**MemoryProvider 接口（对标 Mem0 API）：**

```python
class MemoryProvider(ABC):
    def add(self, user_id: str, memories: list[dict]) → None
    def get(self, user_id: str, search_query: str = None, limit: int = 10) → list[dict]
    def search(self, user_id: str, query: str, limit: int = 5) → list[dict]
    def update(self, user_id: str, memory_id: int, content: str) → None
    def history(self, user_id: str, memory_id: int) → list[dict]
    def delete(self, user_id: str, memory_id: int) → None
```

当前由 `SQLiteMemoryProvider` 实现，未来可加 `Mem0Provider`。

**完整流程举例：用户连续三次在填空题上出错**

| 步骤 | 发生什么 | 谁在做 |
|---|---|---|
| 1 | Quiz 提交答案 | 用户 |
| 2 | Quiz 完成后触发 `extract_memories_from_turn()` | 代码（事件驱动） |
| 3 | LLM 分析对话，返回结构化 JSON | LLM |
| 4 | `seen_count=1`, `confidence=0.7` | Python 逻辑 |
| 5 | 第二次出错，再次触发 | LLM |
| 6 | `seen_count=2`, `confidence=0.75`（取平均） | Python 逻辑 |
| 7 | 第三次出错，`seen_count=3`, `confidence=0.85` | Python 逻辑 |
| 8 | 下次出题前查记忆表，拼入 prompt | Python + LLM |

**触发时机：**

✅ 在**关键交互节点**触发（而非每轮对话）：
- 用户点击"完成费曼讨论"按钮时
- Quiz 提交全部答案后
- 用户主动要求"总结一下我们刚才聊的"

**为什么 timer 不可行：**
1. LLM 生成时间不确定（几秒到几十秒），timer 可能在 LLM 还没返回时就触发
2. timer 回调在新线程执行，SQLAlchemy Session 非线程安全
3. 用户可能关闭页面、连续发消息，timer 无法感知边界情况

**记忆注入示例：**

```python
# generate_quiz() 中注入
memories = MemoryService.search(user_id, query="填空题", limit=5)
if memories:
    weak_points = "\n".join(f"- {m.content}" for m in memories)
    prompt += f"\n\n【学习者易错点】\n{weak_points}\n请针对这些薄弱点出题。"
```

**记忆漂移防护（三层）：**

1. 置信度机制：LLM 提取时附带 confidence，低置信度不自动注入
2. 用户可控：Dashboard UI 让用户查看/编辑/删除记忆
3. 过期衰减：seen_count 低的记忆在检索时权重降低

**引入 Mem0 SDK 替代自研 extractor：**

现在用自研 extractor（LLM prompt + SQLite CRUD），以后如果 Mem0 SDK 更好用了，可以一键替换。只需改 `memory/provider.py` 里的实现，所有调用方代码零改动。

好处：
- 现在自研：零成本、零依赖（SQLite 已有，LLM client 已有）
- 以后切换：Mem0 有成熟的向量搜索、语义去重、跨项目关联
- 避免 vendor lock-in：万一 Mem0 闭源收费了，随时能换

### Phase P3 — Dashboard 记忆管理 UI（~2h）

**做什么：** Dashboard Tab 新增"学习画像"区块，展示 Agent 记住的用户信息。

**为什么：** 当前用户完全看不到 Agent 记住了什么，无法纠正错误记忆，缺乏信任感。

**核心实现：**

```python
# dashboard.py 中的实现思路
with gr.Accordion("🧠 我的学习画像", open=True):
    self.memories_md = gr.Markdown("*加载记忆中...*")

def get_user_memories(user_id: str) -> dict:
    """查 le_memory 表，按 category 分组"""
    stmt = select(Memory).where(Memory.user_id == user_id)
    memories = list(session.exec(stmt).all())
    groups = {}
    for m in memories:
        groups.setdefault(m.category, []).append(m)
    return groups

def render_memories_md(groups: dict) -> str:
    md = ""
    icons = {"profile": "👤", "error_pattern": "⚠️", 
             "preference": "⭐", "cross_project": "🔗"}
    for cat, items in groups.items():
        icon = icons.get(cat, "📌")
        md += f"\n### {icon} {cat}\n"
        for m in items:
            conf = "🟢高" if m.confidence > 0.8 else ("🟡中" if m.confidence > 0.5 else "🔴低")
            md += f"- {m.content} ({conf}, 出现{m.seen_count}次)\n"
    return md or "*暂无记忆数据*"
```

每个记忆后面跟 `[编辑] [删除]` 按钮，点击后弹出输入框让用户修改或删除。

**改进的好处：**
- 用户能看到 Agent 记住的所有信息，按类别分组展示
- 支持手动编辑/删除/忽略记忆
- 置信度可视化（🟢高 / 🟡中 / 🔴低）

**后续优化：**

| 功能 | 怎么做 | 状态 |
|---|---|---|
| 记忆时效性管理 | 加 `expires_at` 字段，定期清理过期旧记忆 | 🔜 后期做 |
| ~~记忆共享~~ | ~~与其他用户分享学习画像~~ | ❌ 砍掉（隐私数据，无实际场景） |

### Phase P4 — 跨项目知识连接

**决策：砍掉。**

**原因：**
- 自动检测成本高（关键词匹配精度低，LLM 判断耗 token）
- 手动标记关联可用性存疑（用户学习已经很累了，没必要加操作负担）
- 实际使用场景少（大多数用户不会同时开多个项目）
- 用户自己知道学过什么，不需要 Agent 提醒

**结论：P0-P3 完成后不再投入资源做此功能。**

---

## 五、设计决策记录

### Q1: 为什么不用 Mem0 Cloud？

项目约束要求最小依赖。Mem0 OSS 同样需要 embedding model + vector store，我们已经有 LLM client，embedding 可直接复用。自研 extractor 用 LLM chat 完成，不需要额外 SDK。

### Q2: 记忆提取会不会太耗 token？

不会。提取只在关键交互节点触发（Feynman 结束、Quiz 完成等），不是每轮对话都做。每次只分析最近 2-3 轮对话，控制 token 消耗。

### Q3: 对话搜索为什么用 LIKE 而不是向量检索？

对话搜索的场景是"我上周跟 AI 聊过 attention 机制，找一下那条记录"——关键词明确、数据量不大、不需要语义理解。SQLite LIKE 完全够用。只有当用户想搜"语义相关"的内容（不记得关键词，搜同义词）时才需要向量检索，这对当前项目来说过度设计了。

### Q4: 对话导出功能有必要吗？

优先级最低。Gradio 页面本身就能复制粘贴，浏览器自带打印为 PDF。建议先不做，等有用户反馈需要再加。

### Q5: 引入 Mem0 SDK 替代自研 extractor 是什么意思？

就是现在用自研 extractor（LLM prompt + SQLite CRUD），以后如果 Mem0 SDK 更好用了，可以一键替换。因为 `MemoryProvider` 是抽象接口，切换只需改 provider 实现，所有调用方代码零改动。

---

## 六、验证方式

| Phase | 验证标准 |
|---|---|
| P0 | 重启后所有 user_id 不再显示 "default"，多用户数据隔离 |
| P1 | 刷新工作台页面 → 对话历史自动恢复；关闭页面重新打开 → Feynman 对话接着上次继续 |
| P2 | 连续几次在 quiz 答错同一类题 → Agent 下次出题自动针对该薄弱点 |
| P3 | Dashboard 能看到 Agent 记住的所有信息，可手动编辑/删除 |

---

## 七、总工作量

| Phase | 工作量 | 交付物 |
|---|---|---|
| P0 | ~1h | user_id 改造，多用户数据隔离 |
| P1 | ~2.5h | 对话持久化，刷新不丢 |
| P2 | ~5h | 长期记忆 + LLM 提取 + Prompt 注入 |
| P3 | ~2h | Dashboard 记忆管理 UI |
| P4 | ❌ 砍掉 | — |
| **总计** | **~10.5h** | **一期交付** |
