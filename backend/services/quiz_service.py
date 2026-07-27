"""查漏补缺测验服务层。

从 QuizPage 抽取所有业务逻辑，适配 Session 参数，返回纯 Python 对象/字典，
不包含 Gradio 组件。所有函数接受 db: Session 作为第一个参数。
"""

from __future__ import annotations

import json
import logging
import time as _time
from typing import Any, Dict, List, Optional, Tuple

from sqlmodel import Session, select

from learning_ext.db.models import KnowledgeNode, QuizAttempt, QuizQuestion
from learning_ext.progress.study import get_next_learnable_nodes
from learning_ext.quiz.service import generate_quiz, grade_answer
from learning_ext.progress.service import get_root_cause_weak_nodes

logger = logging.getLogger(__name__)


# ==================== 静态辅助函数 ====================


def _render_options(options: list[str]) -> str:
    """渲染选项为 Markdown 字符串（每行一个粗体选项）。"""
    if not options:
        return ""
    return "\n".join(f"**{o}**" for o in options)


def _format_ms(ms: int) -> str:
    """格式化毫秒为可读时间字符串。"""
    if ms <= 0:
        return "未记录"
    if ms < 60_000:
        return f"{ms / 1000:.0f}秒"
    minutes = ms // 60_000
    seconds = (ms % 60_000) // 1000
    return f"{minutes}分{seconds}秒"


# ==================== A. 项目加载 ====================


def _load_projects(db: Session) -> List[Tuple[str, str]]:
    """加载项目列表，返回 Choice 列表 [(display_text, value), ...]。"""
    from learning_ext.db.models import LearningProject

    try:
        projs = list(
            db.exec(
                select(LearningProject)
                .order_by(LearningProject.id.desc())
                .limit(50)
            )
        )
        choices = [
            (f"#{p.id} {p.title[:40]}", str(p.id)) for p in projs if p.id is not None
        ]
        return choices
    except Exception:
        logger.exception("加载项目失败")
        return []


# ==================== B. 测验生成 ====================


def _generate_quiz(
    db: Session,
    project_id: str | int,
    count: int = 5,
    qtype: str = "mixed",
) -> Dict[str, Any]:
    """
    生成测验题目。

    Returns:
        dict: {"quiz_id": int, "questions": [{"id": int, "qtype": str, "stem": str, "options": list[str], "explanation": str}, ...]}
    """
    # 解析项目 ID
    pid = _parse_project_id(project_id)
    if pid is None:
        return {"error": "请先选择有效项目"}

    try:
        # 获取薄弱点节点（优先针对薄弱环节出题）
        root_weak = get_root_cause_weak_nodes(db, pid, threshold=0.55, limit=count * 3)
        if root_weak:
            node_ids = [r.node_id for r in root_weak[:count]]
            weak_hint = ""
        else:
            # 没有薄弱点就随机选题（非 mastered 的节点）
            nodes = list(
                db.exec(
                    select(KnowledgeNode)
                    .where(KnowledgeNode.project_id == pid)
                    .where(KnowledgeNode.status != "mastered")
                    .limit(count)
                )
            )
            node_ids = [n.id for n in nodes if n.id is not None]
            weak_hint = ""

        if not node_ids:
            return {"error": "暂无可出题"}

        # 调用 quiz_service.generate_quiz 生成测验
        quiz = generate_quiz(
            db,
            user_id="default",
            node_ids=node_ids,
            project_id=pid,
            count=count,
            qtype=qtype,
        )
        quiz_id = quiz.id

        # 加载题目数据
        questions_list = list(
            db.exec(
                select(QuizQuestion)
                .where(QuizQuestion.quiz_id == quiz_id)
                .order_by(QuizQuestion.id)
            )
        )

        q_list = []
        for q in questions_list:
            opts = json.loads(q.options) if q.options else []
            q_list.append({
                "id": q.id,
                "qtype": q.qtype,
                "stem": q.stem,
                "options": opts,
                "explanation": q.explanation or "",
            })

        if not q_list:
            return {"error": "未生成到题目，请重试"}

        # 构建弱提示（显示本次考察的薄弱点分类）
        if root_weak:
            cause_labels = {
                "boundary": "🎯 可突破薄弱点",
                "direct": "📌 直接薄弱点",
                "upstream": "⬆️ 需先补前置",
            }
            cause_parts = []
            seen = set()
            for r in root_weak[:min(count, len(root_weak))]:
                label = cause_labels.get(r.cause, "📖 知识点")
                if r.cause not in seen:
                    cause_parts.append(f"{label}: {r.title}")
                    seen.add(r.cause)
            if cause_parts:
                weak_hint = "\n" + " | ".join(cause_parts[:3])
            else:
                weak_titles = [r.title for r in root_weak[:min(3, len(root_weak))]]
                weak_hint = f"\n🎯 本次将重点考察你的薄弱点：{', '.join(weak_titles)}"

        return {
            "quiz_id": quiz_id,
            "questions": q_list,
            "total_questions": len(q_list),
            "weak_hint": weak_hint.strip(),
        }

    except Exception as e:
        logger.exception("生成测验失败")
        return {"error": f"生成失败: {str(e)}"}


def _parse_project_id(project_id: Any) -> int | None:
    """解析项目 ID 为整数或 None。"""
    if project_id in (None, "", 0):
        return None
    try:
        return int(project_id)
    except (TypeError, ValueError):
        return None


# ==================== C. 答案提交与批改 ====================


def _submit_answer(
    db: Session,
    quiz_id: int | None,
    q_idx: int,
    questions: List[Dict],
    answers: Dict,
    answer_text: str | None,
    choice_val: str | None,
    client_timer_start_ms: int | float,
) -> Dict[str, Any]:
    """
    提交单题答案并批改。

    Returns:
        dict: {
            "is_correct": bool,
            "feedback": str,
            "error_type": str | None,
            "error_detail": str | None,
            "next_q_idx": int,
            "total_questions": int,
            "elapsed_ms": int | None
        }
    """
    if not questions or q_idx >= len(questions):
        return {
            "is_correct": False,
            "feedback": "无效的题目索引",
            "error_type": None,
            "error_detail": None,
            "next_q_idx": q_idx,
            "total_questions": len(questions),
            "elapsed_ms": None,
        }

    q = questions[q_idx]
    user_answer = (answer_text or "").strip()
    if choice_val:
        user_answer = choice_val.strip()

    if not user_answer:
        return {
            "is_correct": False,
            "feedback": "请输入答案",
            "error_type": None,
            "error_detail": None,
            "next_q_idx": q_idx,
            "total_questions": len(questions),
            "elapsed_ms": None,
        }

    # 计算答题用时
    elapsed_ms = None
    if client_timer_start_ms and isinstance(client_timer_start_ms, (int, float)) and client_timer_start_ms > 0:
        elapsed_ms = int((_time.time() * 1000) - client_timer_start_ms)
        elapsed_ms = max(0, elapsed_ms)

    try:
        # 使用 quiz_service.grade_answer 批改答案
        attempt = grade_answer(
            db,
            question_id=q["id"],
            user_answer=user_answer,
            user_id="default",
            response_time_ms=elapsed_ms,
        )
        is_correct = bool(attempt.is_correct)
        feedback = attempt.feedback or ""
        etype = attempt.error_type or ""
        edetail = attempt.error_detail or ""

        # 错误类型映射
        error_type_map = {
            "concept_gap": ("🔴 概念盲区", "不理解核心概念"),
            "calculation_error": ("🟠 计算失误", "思路对但算错了"),
            "misread": ("🟡 审题错误", "看错/理解错题目要求"),
            "incomplete": ("🟢 回答不完整", "要点有遗漏"),
        }

        if not is_correct and etype in error_type_map:
            label, desc = error_type_map[etype]
            error_md = f"**{label}**\n{edetail or desc}"
        else:
            error_md = ""

        answers[q["id"]] = user_answer
        new_idx = q_idx + 1
        total = len(questions)

        return {
            "is_correct": is_correct,
            "feedback": feedback,
            "error_type": etype if not is_correct else None,
            "error_detail": edetail if not is_correct else None,
            "next_q_idx": new_idx,
            "total_questions": total,
            "elapsed_ms": elapsed_ms,
            "error_md": error_md,
            "result": f"{'✅' if is_correct else '❌'} {'正确' if is_correct else '错误'}\n\n{feedback}",
        }

    except Exception as e:
        logger.exception("批改失败")
        return {
            "is_correct": False,
            "feedback": f"批改失败: {str(e)}",
            "error_type": None,
            "error_detail": None,
            "next_q_idx": q_idx,
            "total_questions": len(questions),
            "elapsed_ms": elapsed_ms,
        }


# ==================== D. 完成检查 ====================


def _check_complete(
    q_idx: int,
    questions: List[Dict],
    answers: Dict,
    db: Session,
) -> Dict[str, Any]:
    """
    检查是否全部答完，计算分数。

    Returns:
        dict: {
            "score": str,
            "correct_count": int,
            "total": int,
            "answered": int,
            "wrong_details": [...]
        }
    """
    if not questions:
        return {"score": "", "correct_count": 0, "total": 0, "answered": 0, "wrong_details": []}

    total = len(questions)
    answered_count = len(answers)

    if answered_count < total:
        return {"score": "", "correct_count": 0, "total": total, "answered": answered_count, "wrong_details": []}

    # 计算得分和错题详情
    correct = 0
    wrong_details = []
    error_type_counts: Dict[str, int] = {}
    total_response_time = 0

    quiz_id = None
    try:
        q_first = questions[0]
        q_obj = db.get(QuizQuestion, q_first["id"])
        if q_obj:
            quiz_id = q_obj.quiz_id
    except Exception:
        pass

    if quiz_id:
        try:
            attempts = list(
                db.exec(
                    select(QuizAttempt)
                    .where(QuizAttempt.question_id.in_([q["id"] for q in questions]))
                )
            )
            for a in attempts:
                is_correct = bool(a.is_correct)
                if is_correct:
                    correct += 1
                else:
                    # 收集错题信息
                    q_obj = db.get(QuizQuestion, a.question_id)
                    detail = {
                        "stem": q_obj.stem if q_obj else "",
                        "user_answer": a.user_answer,
                        "feedback": a.feedback or "",
                        "answer": a.answer if hasattr(a, 'answer') else "",
                    }
                    if a.error_type and a.error_type != "none":
                        detail["error_type"] = a.error_type
                        detail["error_detail"] = a.error_detail or ""
                        error_type_counts[a.error_type] = error_type_counts.get(a.error_type, 0) + 1
                    else:
                        detail["error_type"] = "unknown"
                    wrong_details.append(detail)
                if a.response_time_ms:
                    total_response_time += a.response_time_ms
        except Exception:
            pass

    wrong_count = len(wrong_details)
    score_str = f"**{correct}/{total}** ({correct / total:.0%} 正确率)"
    md_result = f"## 🎉 测验完成！\n\n得分: {score_str}"

    # 平均用时
    if total > 0 and total_response_time > 0:
        avg_time_ms = total_response_time // total
        md_result += f"\n\n⏱️ **平均用时**: {_format_ms(avg_time_ms)}/题"

    # 错误类型分布
    if error_type_counts:
        type_lines = []
        type_labels = {
            "concept_gap": "🔴 概念盲区",
            "calculation_error": "🟠 计算失误",
            "misread": "🟡 审题错误",
            "incomplete": "🟢 回答不完整",
        }
        for etype, cnt in sorted(error_type_counts.items(), key=lambda x: -x[1]):
            label = type_labels.get(etype, etype)
            type_lines.append(f"{label} ×{cnt}")
        md_result += f"\n\n📊 **错题分布**: {' | '.join(type_lines)}"

    if wrong_count > 0:
        md_result += f"\n\n❌ **错题 {wrong_count} 题** — 点击「错题回顾」查看详情"
    else:
        md_result += "\n\n🏆 **全对！太棒了！**"

    return {
        "score": md_result,
        "correct_count": correct,
        "total": total,
        "wrong_details": wrong_details,
        "error_type_counts": error_type_counts,
    }


# ==================== E. 薄弱点分析 ====================


def _analyze_weakness(db: Session) -> str:
    """分析薄弱点并触发记忆提取，返回诊断文本字符串。"""
    try:
        # 构造 quiz_results 用于提取记忆
        results = []
        error_type_counts: Dict[str, int] = {}

        with db:
            attempts = list(
                db.exec(
                    select(QuizAttempt)
                    .order_by(QuizAttempt.id.desc())
                    .limit(20)
                )
            )
            for a in attempts:
                q = db.get(QuizQuestion, a.question_id)
                if q:
                    results.append({
                        "question": q.stem[:80],
                        "correct": bool(a.is_correct),
                        "feedback": a.feedback or "",
                    })
                    if not bool(a.is_correct) and a.error_type and a.error_type != "none":
                        error_type_counts[a.error_type] = error_type_counts.get(a.error_type, 0) + 1

        # 提取学习记忆（调用 memory 相关服务）
        try:
            from learning_ext.memory.extractor import extract_from_quiz_completion
            from learning_ext.memory.service import MemoryService
            from learning_ext.memory.provider import SQLiteMemoryProvider
            from ktem.db.engine import engine as _engine

            svc = MemoryService(SQLiteMemoryProvider(_engine))
            count = extract_from_quiz_completion(svc, "default", results)
        except Exception as e:
            logger.exception("记忆提取失败")
            count = 0

        # 生成错误类型诊断
        diagnosis_parts = [f"✅ 已提取 {count} 条学习记忆"]

        if error_type_counts:
            type_labels = {
                "concept_gap": "概念盲区（不理解核心原理）",
                "calculation_error": "计算失误（思路对但算错）",
                "misread": "审题错误（看错题/理解错要求）",
                "incomplete": "回答不完整（要点有遗漏）",
            }
            sorted_types = sorted(error_type_counts.items(), key=lambda x: -x[1])
            top = sorted_types[0]
            diagnosis_parts.append(f"\n📊 近 20 题错题分布：")
            for etype, cnt in sorted_types:
                label = type_labels.get(etype, etype)
                diagnosis_parts.append(f"  - {label} ×{cnt}")

            if top[0] == "concept_gap":
                diagnosis_parts.append("\n💡 建议：概念盲区需要回到知识点重新学习，不要盲目刷题。")
            elif top[0] == "calculation_error":
                diagnosis_parts.append("\n💡 建议：计算失误说明思路是对的，多做练习巩固即可。")
            elif top[0] == "misread":
                diagnosis_parts.append("\n💡 建议：审题错误建议在答题前先圈出关键词。")
            else:
                diagnosis_parts.append("\n💡 建议：回答不完整需要完善知识点的完整表述。")

        return "\n".join(diagnosis_parts)

    except Exception as e:
        logger.exception("分析薄弱点失败")
        return f"⚠️ 分析失败: {str(e)}"


# ==================== F. 错题回顾 ====================


def _review_wrong(db: Session) -> str:
    """展示错题详情，返回 Markdown 文本字符串。"""
    try:
        with db:
            wrong_attempts = list(
                db.exec(
                    select(QuizAttempt)
                    .join(QuizQuestion)
                    .where(QuizAttempt.is_correct == False)
                    .order_by(QuizAttempt.attempted_at.desc())
                    .limit(20)
                )
            )

        if not wrong_attempts:
            return "✅ 暂无错题记录"

        lines = ["## ❌ 错题回顾"]
        for i, a in enumerate(wrong_attempts[:10], 1):
            q = db.get(QuizQuestion, a.question_id)
            stem = q.stem if q else "(题目已删除)"
            lines.append(f"\n### 第 {i} 题")
            lines.append(f"**题目**: {stem}")
            lines.append(f"**你的答案**: {a.user_answer}")

            if a.error_type and a.error_type != "none":
                type_labels = {
                    "concept_gap": "🔴 概念盲区",
                    "calculation_error": "🟠 计算失误",
                    "misread": "🟡 审题错误",
                    "incomplete": "🟢 回答不完整",
                }
                label = type_labels.get(a.error_type, a.error_type)
                lines.append(f"**错误类型**: {label}")
                if a.error_detail:
                    lines.append(f"→ {a.error_detail}")

            if a.response_time_ms:
                lines.append(f"**用时**: {_format_ms(a.response_time_ms)}")

            if a.feedback:
                lines.append(f"**解析**: {a.feedback}")

        md = "\n".join(lines)
        return f"共 {len(wrong_attempts)} 道错题（显示最近 10 道）\n\n{md}"

    except Exception as e:
        logger.exception("错题回顾失败")
        return f"❌ 加载错题失败: {str(e)}"