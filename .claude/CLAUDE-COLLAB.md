# Claude 协作指令 (CLAUDE-COLLAB.md)

> 本文件指导所有 Claude 实例如何协作，避免重复劳动和冲突。
> **每个 Claude 实例开始工作前，必须 Read 此文件。**

## 协作协议

### 1. 开工前检查清单
```
□ 已 Read .claude/TASK_BOARD.md，确认没有重复任务
□ 已 Read AGENTS.md，了解项目约定
□ 已 Read PROJECT_LEDGER.md，了解当前状态
□ 明确自己要做什么、不做什么
```

### 2. 任务锁定机制
- 开始做某件事时，先在 TASK_BOARD.md 的"进行中任务"登记
- 涉及的文件列表写清楚
- 完成后更新为"已完成"并记录遗留问题

### 3. 文件修改冲突预防
- 多个 Claude 改同一个文件 → 在 TASK_BOARD.md "冲突协调区"协商顺序
- 优先保证独立模块并行，避免竞争同一文件

### 4. 信息同步
- 发现的架构问题 → 写入 TASK_BOARD.md "发现与决策记录"
- 重要决策 → 同时更新 PROJECT_LEDGER.md 的 Decision Records
- 完成的功能 → 更新 PROJECT_LEDGER.md 的 Operation Log

### 5. 不要做的事
- 不要重复已经有人在做的工作
- 不要修改别人正在锁定的文件（除非紧急）
- 不要忽略 TASK_BOARD.md 上登记的任务（先检查再决定）

## 当前各实例职责分工建议

| 实例 | 推荐职责 | 原因 |
|------|---------|------|
| Claude A (主控) | 协调、汇总、写文档、更新黑板 | 需要全局视角 |
| Claude B | 代码审查 + 找 bug | 专注质量 |
| Claude C | 功能实现 + 重构 | 专注编码 |
| Claude D | 测试 + 验证 | 专注验证 |

> 你有多少个实例？各自想做什么？可以告诉我，我来帮你分配。

## 快速命令参考

```bash
# 查看黑板状态（任何 Claude 都能读）
cat .claude/TASK_BOARD.md

# 查看项目账本
cat PROJECT_LEDGER.md

# 查看开发指南
cat AGENTS.md
```

---
*创建时间: 2026-07-25*
