# Claude-C 专属任务指令

## 你是 Claude-C — 架构与数据一致性专家

## 你的唯一任务：P1 — user_id 全量接入

### 背景
- 架构健康检查发现：`context.py` 的 `get_user_id()` 实际只返回 `"default"`，从未真正从Gradio app获取uid
- 扫描到 **20+处** `user_id="default"` 硬编码，分布在多个 service 和 page 文件
- 多用户隔离是基础能力，渐进式改造尚未完成

### 你必须做什么（只做这些）

1. **修改 `learning_ext/context.py`**
   - `resolve_user_id()` 已经可用 — 确保所有调用方都用它
   - `get_user_id()` 保留但标记为 deprecated（回退到 fallback）
   - 不要删除 "default" 回退，改为显式的 `_DEPRECATED_DEFAULT = "default"`

2. **全量扫描并替换所有硬编码**
   - 执行 grep: `user_id="default"` 或 `user_id='default'`
   - 找到以下位置全部替换（共约20+处）：
     - `learning_ext/audit/service.py` (2处)
     - `learning_ext/dashboard/service.py` (2处)
     - `learning_ext/fsrs_review/service.py` (3处)
     - `learning_ext/errors/service.py` (3处)
     - `learning_ext/daily_report/service.py` (1处)
     - `learning_ext/project_ops.py` (1处)
     - `learning_ext/quiz/service.py` (1处)
     - `learning_ext/path_generator/service.py` (1处)
     - `learning_ext/notes/service.py` (2处)
     - `learning_ext/progress/service.py` (1处)
     - `learning_ext/pages/error_book.py` (2处)
     - `learning_ext/pages/path_generator.py` (2处)
     - `learning_ext/pages/review.py` (4处)
     - `learning_ext/pages/study_workbench.py` (4处)

3. **替换策略**
   - Service 函数：保持函数签名不变（user_id 已有默认参数），但在函数体内调用 `resolve_user_id(user_id)` 替代硬编码
   - Page 事件处理函数：从 Gradio 事件参数获取真实 uid，传入 service
   - 不要改变函数的调用方式，只改内部逻辑

4. **验证**
   - 完成后执行 grep: `grep -n 'user_id.*"default"' learning_ext/`
   - 预期结果只剩：context.py 的 fallback 定义 + models.py 的 Field default
   - 运行 `python -m pytest tests/ -v` 确保不破坏现有测试

5. **更新 PROJECT_LEDGER.md**
   - 在 Decision Records 追加 DR-004：user_id 全量接入完成
   - 在 Operation Log 追加记录

### 你只能改这些文件
- `learning_ext/context.py`（核心修改）
- 上面列出的所有 service.py 和 pages/*.py（只改 user_id 硬编码）
- `PROJECT_LEDGER.md`（追加记录）

### 你绝对不能碰的文件
- ❌ learning_ext/db/models.py（不改字段定义）
- ❌ learning_ext/app.py（不改Tab注册）
- ❌ learning_ext/practice/auto_setup.py（Claude-B在做）
- ❌ learning_ext/daily_report/service.py（只改user_id，不改定时调度）
- ❌ learning_ext/pages/path_generator.py（Claude-D在做UI）
- ❌ learning_ext/pages/study_workbench.py（只改user_id，不改dry-run/UI）
- ❌ tests/*（Claude-A在做）

### 完成后必须做
1. 读 `.claude/TASK_BOARD.md`
2. 把 `- [ ] P1: user_id 全量接入` 改为 `- [x]`
3. 在"已完成(今日)"追加一行：`- [x] ... | Claude-C | 完成: HH:MM`
4. 在"发现与决策记录"追加：`[Claude-C] 日期 - 你的发现`
5. **不要做任何其他事，等主控重新分配下一轮**

---
*分配者: 主控Claude | 时间: 2026-07-25 16:00*
