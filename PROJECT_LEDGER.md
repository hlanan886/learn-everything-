# 学习 Agent (Learn Everything) — 项目账本

## Identity
- **Project id**: learn-everything
- **Owner**: Local (ZhuanZ)
- **Current objective**: 构建 Windows 桌面学习平台，AI 生成学习路线 + FSRS 间隔复习 + 测验查漏补缺
- **Non-goals**: 不修改 Kotaemon 底座；不实现多租户/企业级 RBAC；不执行用户代码
- **Risk level**: 中等（调用外部 LLM API、读写本地 SQLite、影响用户学习数据）

## Current State
- **Active phase**: Phase 3+ (查漏补缺+看板增强) → Phase 4 (全面实现)
- **Current status**: 核心学习循环完整，8 个功能全部已实现（原"占位功能"均已落地）
- **Next decision point**: 是否引入用户认证和多租户隔离
- **Open blockers**: 无

## Constraints
- **Technical**: Windows 桌面应用、PyWebView + Gradio + SQLite、Python 3.10+
- **Policy/safety**: 不调用未授权外部 API、不存储用户敏感凭证
- **Data/security**: 所有数据存储在本地 SQLite、LLM key 存 kotaemon/.env
- **Budget/time**: MVP 优先，逐步增强

## Decision Records
| ID | Date | Decision | Evidence IDs | Owner | Revisit Trigger |
|---|---|---|---|---|---|
| DR-001 | 2026-07-24 | 采用 PyWebView + Gradio 而非纯浏览器方案 | AGENTS.md, launcher.py | Local | 需要跨平台时重新评估 |
| DR-002 | 2026-07-24 | 所有新功能融入现有 Tab，不开新 Tab | 用户需求确认 | Local | 功能复杂度增加时需重新评估 |
| DR-003 | 2026-07-24 | user_id 渐进式改造：先加 context.py + 关键入口，不一次性全改 | P0 修复计划 | Local | 多用户场景启动时 |

## Operation Log
| ID | Date | Action | Reason | Evidence IDs | Risk | Rollback | Result |
|---|---|---|---|---|---|---|---|
| OP-001 | 2026-07-24 | 实现 7 个占位功能 | 产品完整性 | [计划文档] | 低 | git revert | 全部语法检查通过 |
| OP-002 | 2026-07-24 | P0 修复：状态机验证 + user_id 传递 + Project Ledger | 架构健康检查发现 | [体检报告] | 低 | git revert | 进行中 |
| OP-003 | 2026-07-25 | Golden Quiz Set + 回归测试体系 (26 tests, all pass) | 无评估体系 | test_golden_quiz.py | 低 | git revert | 全部通过 |
| OP-004 | 2026-07-25 | dry-run确认 + 日报调度器 + user_id全量接入 + UX优化(开始学习按钮/新手引导/tab持久化) | 架构健康检查8项优化 | auto_setup.py, daily_report/service.py, context.py, pages/*.py, app.py | 低 | git revert | 全部完成，4实例任务闭环 |

## Version History
| Version | Date | Change | Reason | Evidence IDs | Eval/Gate Result |
|---|---|---|---|---|---|
| 0.1 | 2026-07-24 | 初始版本：创建 Project Ledger | 架构合规要求 | - | - |
| 0.2 | 2026-07-25 | 核心学习循环完整：Golden Quiz Set(26 tests) + dry-run/rollback + 日报调度器 + user_id全量接入 + UX优化(开始学习按钮/新手引导/tab持久化/状态持久化) + 看板空状态修复 | 架构健康检查8项优化全部实施 | auto_setup.py, daily_report/service.py, context.py, project_ops.py, progress/service.py, pages/*.py, app.py, dashboard.py, README.md, USER_GUIDE.md, PROJECT_LEDGER.md | PASS | 语法检查通过，应用正常启动 |

## Gate Log
| Gate ID | Date | Gate | Subject | Result | Evidence IDs | Waiver |
|---|---|---|---|---|---|---|
| GT-001 | 2026-07-24 | 代码审查 | 7 个占位功能实现 | PASS | 语法检查全部通过 | - |
| GT-002 | 2026-07-25 | 回归测试 | Golden Quiz Set + 回归测试体系 | PASS | 26/26 tests pass | - |
| GT-003 | 2026-07-25 | UX 优化 | Claude-D: 开始学习按钮 + 今日任务面板 + 新手引导模态框 | PASS | 8 文件语法检查通过，应用正常启动 | - |
| GT-004 | 2026-07-25 | 文档一致性 | README/USER_GUIDE/app.py 注释同步 | PASS | 所有功能已实现标记更新，过时Tab(帮助)移除 | - |
