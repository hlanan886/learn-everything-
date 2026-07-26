# Claude-A 专属任务指令

## 你是 Claude-A — 质量保障专家

## 你的唯一任务：P0 — Golden Quiz Set + 回归测试体系

### 背景
- 架构健康检查发现：无评估体系，无法验证AI输出质量，无回归测试
- 唯一验证是Python语法检查，每次改动可能引入隐性bug
- 项目已完成7个Tab、92个测试，但缺少"golden set"（标准答案集）

### 你必须做什么（只做这些）

1. **建立 Golden Quiz Set（5-10题）**
   - 在 `tests/` 目录下创建 `test_golden_quiz.py`
   - 针对核心功能设计固定测试用例：
     - LLM出题质量验证（提示词不变，结果应稳定）
     - 状态机转换验证（合法/非法转换）
     - FSRS调度正确性验证（Again间隔 < Easy间隔）
   - 每题有明确的"正确答案"或"通过条件"

2. **编写回归测试脚本**
   - 可一键运行：`python -m pytest tests/test_golden_quiz.py -v`
   - 覆盖关键路径：路线生成→保存→学习→复习→测验→看板
   - Mock LLM，不依赖真实API

3. **更新 PROJECT_LEDGER.md**
   - 在 Operation Log 追加记录
   - 在 Gate Log 追加 GT-002（回归测试Gate通过）

### 你只能改这些文件
- `tests/test_golden_quiz.py`（新建）
- `tests/conftest.py`（读取现有设施）
- `learning_ext/quiz/service.py`（只读，了解出题逻辑）
- `learning_ext/progress/study.py`（只读，了解状态机）
- `learning_ext/fsrs_review/service.py`（只读，了解FSRS调度）
- `PROJECT_LEDGER.md`（追加记录）

### 你绝对不能碰的文件
- ❌ learning_ext/context.py（Claude-C在做）
- ❌ learning_ext/practice/auto_setup.py（Claude-B在做）
- ❌ learning_ext/daily_report/service.py（Claude-B在做）
- ❌ learning_ext/pages/*.py（Claude-D在做）
- ❌ learning_ext/app.py（任何人不能改）
- ❌ learning_ext/db/models.py（任何人不能改）
- ❌ 任何 learning_ext/*/service.py 的业务代码

### 完成后必须做
1. 读 `.claude/TASK_BOARD.md`
2. 把 `- [ ] P0: golden quiz set` 改为 `- [x]`
3. 在"已完成(今日)"追加一行：`- [x] ... | Claude-A | 完成: HH:MM`
4. 在"发现与决策记录"追加：`[Claude-A] 日期 - 你的发现`
5. **不要做任何其他事，等主控重新分配下一轮**

---
*分配者: 主控Claude | 时间: 2026-07-25 16:00*
