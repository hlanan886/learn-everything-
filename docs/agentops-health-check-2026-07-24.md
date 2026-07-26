# 学习 Agent (Learn Everything) — 架构健康检查报告

> 生成时间：2026-07-24
> 审查范围：`d:\learn-everything-main\learning_ext\` 及关联文件
> 审查方式：只读代码审计 + 完整架构基线对比（对标 Agent Architecture Baseline）
> 注：本次审查基于最新代码状态（含 6 项 UX 优化已实施）

---

## 体检结论

- **判定**：risky
- **适用模板**：T3 Production Project（Windows 桌面应用，调用外部 LLM API，读写本地 SQLite，有 FSRS/测验/多 Agent 协作等生产级组件）
- **一句话结论**：核心学习循环已完整实现且 UX 持续增强，但缺少评估回归体系、prompt 版本管理和操作门控，暂不具备稳定发布条件。
- **置信度**：high（基于完整代码库审查）

---

## 用户目标与审查边界

- **我理解的目标**：为用户想要学习的内容自动生成学习路线 → AI 生成教学内容 → 工作台逐个知识点推进 → FSRS 间隔复习 → 测验查漏补缺 → 看板可视化。Windows 桌面应用，双击即用。定位为个人/小团队学习工具。
- **已向用户确认的信息**：无（本次为快速审查，基于代码证据推断）
- **当前假设**：单用户使用同一安装实例（SQLite 本地存储）；LLM 调用走 OpenAI Compatible 协议（DeepSeek/GLM/Qwen/OpenAI/Ollama）；不调用未授权外部 API；不执行用户代码。
- **不在本次审查范围内**：Kotaemon 底座代码质量、PyInstaller 打包流程、Gradio 主题细节。

---

## 完整架构基线

| 基线组件 | 难度要求(T3) | 状态 | 当前证据 | 缺口 / 不需要的理由 |
|---|---|---|---|---|
| System boundary | required | present | README/AGENTS.md/PROJECT_LEDGER.md 明确功能矩阵、非目标、风险等级 | 无 |
| Task intake | required | weak | 选题输入框无意图分类，无约束提取/拒绝规则 | 路由仅靠文本输入 |
| Identity/session scope | required | adequate | `user_id` 字段存在于所有模型，context.py 提供 resolve_user_id()，默认 "default" | 渐进式改造中，尚未全量接入 |
| Agent loop | required | strong | path_generator→progress→quiz→dashboard 形成完整闭环，三栏布局+事件驱动 | 观察→计划→执行→反思循环隐式存在 |
| Planner | required | strong | path_generator/service.py 生成知识 DAG，支持 batch audit + replace | 完整 |
| Router | required | missing | 无任务分类器或路由表 | 所有请求走同一入口 |
| Executor | required | adequate | Gradio 事件绑定 + LLM client 重试/超时/限流 | 工具调用无 schema 验证 |
| Reflector | required | weak | audit/service.py 可做内容审查但仅手动触发 | 无自动反思循环 |
| Terminator | required | adequate | 各页面有明确的完成/重置状态 | 后台线程无优雅退出机制 |
| Typed messages | required | adequate | SQLModel 定义 11+ 张表，字段完整有外键 | 无正式消息 schema |
| State schema | required | strong | 节点 status 有状态机 + `_VALID_TRANSITIONS` 验证 + `set_node_status()` | 迁移规则已校验 |
| Tool schema | required | adequate | LLM client 有 chat/chat_json，参数明确 | 无 idempotency 保证 |
| Artifact schema | optional | adequate | NodeResource/NodeNote 有 title/url/type/preview | 无 checksum/provenance |
| Handoff schema | not-needed | N/A | 单 Agent 模式为主，multiagent 为对话模式切换 | T3 可选 |
| Model layer | required | adequate | llm/client.py 有配置缓存(5s)/重试/指数退避/流式/可观测性注入 | 无 prompt versioning |
| Context assembly | required | strong | MemoryService 注入上下文 + RAG 检索 + 记忆激活提示 | 无 token budget 控制 |
| Working memory | required | adequate | gr.State 管理会话状态 | 无显式 scratchpad |
| Short-term memory | required | strong | ConversationService 持久化对话历史，resume/reload | 完整 |
| Long-term memory | required | strong | MemoryProvider + extractor + service + 4 类别 + TTL | 无 conflict resolution 规则 |
| Tool layer | required | adequate | 资料抓取/环境配置/笔记/导出 | 无 rollback |
| Code sandbox | not-needed | N/A | 不执行用户代码，仅生成教学内容 | 不涉及 |
| Project ledger | required | present | PROJECT_LEDGER.md 有 Identity/State/Constraints/Decisions/Operations/Versions/Gates | 部分字段更新不及时 |
| Evidence system | required | weak | Gate log 仅有 1 条记录 (GT-001 语法检查) | 缺乏 claim-to-evidence 映射 |
| Gate system | required | weak | 有 gate log 结构但无 operation gate 强制执行 | 无 release gate |
| Workspace/artifacts | required | adequate | SQLite 存储所有数据，导出模块支持 Anki/MD/HTML | 无版本化 |
| Agent registry | optional | not-needed | 单 Agent 为主 | T3 可选 |
| Multi-agent handoff | optional | adequate | orchestrator.py 4 角色链式，已接入工作台对话 | 无 handoff lifecycle |
| Observability | required | adequate | MetricsCollector 记录 LLM 调用延迟/错误率 | 数据仅存内存 |
| Evaluation | required | missing | 无 golden task 集、无回归测试、无 eval runner | 唯一验证是 Python 语法检查 |
| Guardrails/security | required | adequate | safety/filters.py 有输入过滤(截断/null字节)+输出验证+RateLimiter | 无 prompt injection 深度检测 |
| Deployment/runtime | required | strong | launcher.py 双进程(PyWebView+Gradio)+端口探测+日志转发+优雅关闭 | 有 setup.bat/run.bat/build_exe.bat |
| Operations/runbook | required | weak | README 有快速开始，无 incident response/stuck-run 处理 | 首次使用需手动排查 |
| Self-evolution | optional | missing | 无反馈→改进→评估→回滚闭环 | T3 可选 |

---

## 缺失组件清单

| 优先级 | 缺失组件 | 为什么重要 | 建议补齐方式 |
|---|---|---|---|
| P0 | **Evaluation 评估体系** | 无法量化 AI 输出质量，无回归测试意味着每次改动可能引入隐性 bug | 建立 5-10 题 golden quiz set + 自动化回归脚本 |
| P0 | **Operation Gate 执行门控** | 环境配置直接执行 shell 命令，无 dry-run 确认和 rollback | 在 auto_setup 前加确认步骤 + 失败回滚 |
| P1 | **Prompt Versioning** | 提示词变更无法追溯，出问题不知道是哪版导致的 | 给 SYSTEM prompts 加版本号，存储到 DB 或 JSON 文件 |
| P1 | **Stuck-run Recovery** | 后台线程崩溃后无恢复机制，可能导致内容生成卡住 | 加 le_task 表的 timeout 检测 + 重试队列 |
| P1 | **Memory Conflict Resolution** | 多条矛盾记忆共存时无解决规则（如"喜欢中文"vs"喜欢英文"） | 添加 newer-wins 或 source-of-truth 优先级 |
| P2 | **Trace/Span System** | 只有指标计数，无法追踪单次完整请求链路 | 加 request_id 贯穿 LLM→memory→DB |
| P2 | **Session Timeout/Retention** | 对话历史和记忆无清理策略 | 按 CATEGORY_EXPIRY 定期清理过期数据 |
| P3 | **Self-Evolution Loop** | 依赖人工发现 prompt 问题，无持续改进机制 | 收集用户反馈→prompt 优化→eval 验证 |

---

## 架构地图

| 模块 | 当前证据 | 评分 | 说明 |
|---|---|---|---|
| 路由/选题 | path_generator/service.py | strong | DAG 生成→审计→保存完整闭环 |
| 知识图谱 | db/models.py KnowledgeNode/Edge | strong | 11+ 表，字段完整，外键约束 |
| 节点状态机 | progress/study.py | strong | 5 状态 + 合法转换验证 + 前置依赖解锁 |
| FSRS 复习 | fsrs_review/service.py | strong | v6 算法 + 4 档评分 + stability/difficulty 回写 |
| 测验系统 | quiz/service.py + pages/quiz.py | strong | 4 题型 + AI 批改 + 薄弱点优先 + 针对性提示 |
| 错题本 | errors/service.py + pages/error_book.py | strong | 聚合/分组/统计 + 独立 Tab 展示 |
| 记忆层 | memory/ 目录 | strong | Provider + Service + Extractor + Conversation 四层 |
| 多 Agent | multiagent/orchestrator.py | adequate | 4 角色链式，但无角色矩阵文档 |
| 费曼/苏格拉底 | feynman/service.py | adequate | 两种模式可用 |
| 导出 | exporter/service.py | adequate | Anki/MD/HTML 三种格式 |
| 看板 | dashboard/service.py + pages/dashboard.py | strong | 6 指标 + Plotly 图表 + 日报 + 记忆管理 |
| 安全护栏 | safety/filters.py | adequate | 输入过滤 + 限流，无 prompt injection |
| 可观测性 | observability/metrics.py | adequate | 内存指标 + 健康面板 |
| UI 层 | pages/*.py | strong | 9 个 Tab，三栏布局，JS hook |
| 项目账本 | PROJECT_LEDGER.md | adequate | 结构完整但部分字段更新不及时 |
| 评估体系 | 无 | missing | 唯一验证是 Python 语法检查 |
| 操作门控 | 无 | missing | 无 operation gate 强制执行 |
| Prompt 版本 | 无 | missing | 提示词硬编码在 service 文件中 |

---

## 功能审查报告

| 功能/能力 | 是否存在 | 完整度 | 主要问题 | 建议 |
|---|---|---|---|---|
| 选题→路线生成 | ✅ | 95% | 无 prompt versioning | 给 SYSTEM prompt 加版本号 |
| 路线调整 | ✅ | 90% | refine 无 eval 验证 | 加 golden refine cases |
| 教学内容生成 | ✅ | 85% | 后台线程无超时监控 | 加 task timeout + retry |
| 环境配置 | ⚠️ | 60% | 无 dry-run 确认 | 加预览确认步骤 |
| AI 助教对话 | ✅ | 85% | 无 prompt injection 防护 | 对用户输入做 HTML 转义 |
| 划词解释 | ✅ | 90% | 无 term 缓存 | 对常见术语加本地缓存 |
| FSRS 复习 | ✅ | 90% | 卡片生成无批量控制 | 加 batch size 限制 |
| 测验系统 | ✅ | 90% | 无 golden test set | 建 5-10 题回归集 |
| 错题本 | ✅ | 85% | 刚新建，待用户使用验证 | 收集真实错题数据 |
| 学习看板 | ✅ | 85% | 甘特图用 bar chart 模拟 | 改用真正甘特图组件 |
| 记忆层 | ✅ | 85% | 无 conflict resolution | 加 newer-wins 规则 |
| 多 Agent | ✅ | 70% | 无角色矩阵文档 | 补 role matrix |
| 导出 | ✅ | 80% | Anki 是 TSV 非 apkg | 注明格式差异 |
| 日报 | ✅ | 60% | 只能手动触发 | 加定时调度器 |
| UX 优化(新) | ✅ | 85% | 进度条/记忆标签/上节回顾/错题本Tab/主动记忆提醒/针对性提示 | 待用户反馈迭代 |

---

## 关键问题

| 优先级 | 问题 | 为什么重要 | 建议修复 |
|---|---|---|---|
| P0 | 无评估体系 | 无法验证 AI 输出质量，改动可能引入隐性回归 | 建 5-10 题 golden quiz set + 自动化回归 |
| P0 | 环境配置无确认 | 直接执行 shell 命令，用户可能误操作 | 加 dry-run 预览 + 二次确认 |
| P1 | user_id 渐进式改造未完成 | context.py 仍返回 "default"，部分 service 未接入真实 uid | 完成全量接入，移除 "default" 回退 |
| P1 | 后台线程无优雅退出 | _persist_chat / _extract_memories_bg 用 daemon thread，应用关闭时可能丢数据 | 加 shutdown hook 等待线程完成 |
| P1 | 记忆无冲突解决 | 矛盾记忆共存时无解决规则 | 加 newer-wins 或 source priority |
| P2 | 无 prompt versioning | 提示词变更无法追溯 | 给每个 SYSTEM prompt 加 version 字段 |
| P2 | 无 trace/span | 无法追踪单次请求完整链路 | 加 request_id 贯穿 LLM→memory→DB |
| P3 | 无自进化循环 | 依赖人工发现 prompt 问题 | 收集用户反馈→自动改进→eval 验证 |

---

## 优化建议

| 优先级 | 建议 | 预期收益 | 实施成本 | 验收方式 |
|---|---|---|---|---|
| P0 | 建立 5-10 题 golden quiz set | 防止 AI 出题质量退化 | 2h | 回归测试通过率 100% |
| P0 | 环境配置加 dry-run 确认 | 防止误操作执行危险命令 | 1h | 用户确认后才会执行 |
| P1 | 完成 user_id 全量接入 | 多用户隔离基础 | 4h | 所有 service 使用 resolve_user_id() |
| P1 | 后台线程加 graceful shutdown | 防止应用关闭时数据丢失 | 1h | graceful shutdown 后数据完整 |
| P1 | 记忆层加 conflict resolution | 避免矛盾记忆影响 AI 判断 | 2h | 矛盾记忆 newer-wins 验证 |
| P2 | Prompt versioning | 可追溯提示词变更 | 2h | 每次 prompt 变更有 version + changelog |
| P2 | 日报加定时调度 | 自动化日报生成 | 1h | cron 触发日报生成 |
| P3 | 自进化反馈循环 | 持续改进 prompt 质量 | 8h | feedback→improve→eval 闭环 |

---

## 下一步

1. **P0 立即执行**：建立 golden quiz set（5-10 题），确保测验质量不会退化
2. **P0 立即执行**：环境配置加 dry-run 确认步骤，防止误操作
3. **P1 本周内**：完成 user_id 全量接入，移除 "default" 回退
4. **P1 本月内**：后台线程加 graceful shutdown，记忆层加 conflict resolution
5. **P2 下月**：Prompt versioning + trace/span 系统

---

*本报告仅做架构健康检查，未修改任何源代码文件。*
*实际代码修改由 separate implementation request 完成。*
