# Claude-B 专属任务指令

## 你是 Claude-B — 安全与工程规范专家

## 你的唯一任务：P0 — 环境配置 dry-run 确认 + P2 — 日报定时调度器

### 背景
- 架构健康检查发现：环境配置直接执行shell命令，无dry-run确认和rollback
- 用户可能误操作执行危险命令
- 日报功能存在但只能手动触发，无定时调度器

### 你必须做什么（只做这些）

#### 第一部分：环境配置 dry-run 确认（P0）

1. **在 `learning_ext/practice/auto_setup.py` 增加 dry-run 模式**
   - 新增函数 `preview_commands(env_checklist_md, background)` — 返回待执行的命令列表（不调用subprocess）
   - 修改现有 `run_all_commands()` 或 `_auto_setup`，增加二次确认步骤
   - 失败时支持 rollback（回滚已执行的命令）

2. **UI层改动**
   - 在 `learning_ext/pages/study_workbench.py` 中，执行前显示预览面板
   - 用户看到命令列表 → 确认/拒绝 → 确认后执行
   - **注意：只改 `_auto_setup` 方法附近的预览展示逻辑**

#### 第二部分：日报定时调度器（P2）

3. **在 `learning_ext/daily_report/service.py` 增加定时触发**
   - 使用轻量级 scheduler（如 `schedule` 库或 `threading.Timer`）
   - 默认每天固定时间自动生成日报
   - 支持手动触发覆盖自动触发

### 你只能改这些文件
- `learning_ext/practice/auto_setup.py`（核心修改）
- `learning_ext/pages/study_workbench.py`（只改 `_auto_setup` 方法，不改其他方法）
- `learning_ext/daily_report/service.py`（加定时触发）

### 你绝对不能碰的文件
- ❌ learning_ext/context.py（Claude-C在做）
- ❌ tests/*（Claude-A在做）
- ❌ learning_ext/pages/path_generator.py（Claude-D在做）
- ❌ learning_ext/app.py（任何人不能改）
- ❌ learning_ext/db/models.py（任何人不能改）
- ❌ 任何 quiz/fsrs_review/memory 相关代码

### 完成后必须做
1. 读 `.claude/TASK_BOARD.md`
2. 把 `- [ ] P0: 环境配置 dry-run` 改为 `- [x]`
3. 在"已完成(今日)"追加一行：`- [x] ... | Claude-B | 完成: HH:MM`
4. 在"发现与决策记录"追加：`[Claude-B] 日期 - 你的发现`
5. **不要做任何其他事，等主控重新分配下一轮**

---
*分配者: 主控Claude | 时间: 2026-07-25 16:00*
