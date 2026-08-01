from __future__ import annotations
"""测验出题与批改路由 — 接真实 learning_ext.quiz.service.

原实现为桩代码（mock 题 / 假分数 / 空历史），现改为：
- generate → 真实 AI 出题（不含 answer 防作弊）
- attempt  → 逐题 grade_answer 批改 + 回写掌握度 + 触发记忆提取
- history  → 真实作答历史
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime
from backend.services.study_service import StudyService
from backend.deps import get_db
from learning_ext.db.models import QuizQuestion, QuizAttempt
from sqlmodel import select

router = APIRouter(prefix="/api/quiz", tags=["quiz"])


class QuizGenerateRequest(BaseModel):
    node_ids: List[int]
    count: int = 5
    qtype: str = "mixed"


class QuizAnswerItem(BaseModel):
    question_id: int
    user_answer: str


class QuizAttemptRequest(BaseModel):
    answers: List[QuizAnswerItem]
    time_spent_ms: int = 0


class QuizResponse(BaseModel):
    questions: list
    generated_at: str


@router.post("/generate", response_model=QuizResponse)
async def generate_quiz(req: QuizGenerateRequest, db: Session = Depends(get_db)):
    """真实 AI 出题，返回题目（不含 answer，防前端作弊）."""
    try:
        from learning_ext.quiz.service import generate_quiz as gen
        result = gen(
            db,
            user_id="default",
            node_ids=req.node_ids,
            project_id=None,
            count=req.count,
            qtype=req.qtype,
        )
        # 读取题目（不含 answer）
        questions = _read_questions(db, result.id, include_answer=False)
        return {"questions": questions, "generated_at": datetime.utcnow().isoformat()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"测验生成失败: {str(e)}")


@router.get("/node/{node_id}")
@router.get("/node/{node_id}/")
def get_quiz_for_node(node_id: int, db: Session = Depends(get_db)):
    """读取某节点最近一次测验的题目（不含 answer）."""
    try:
        from learning_ext.db.models import Quiz
        quiz = db.exec(
            select(Quiz)
            .where(Quiz.scope_node_ids.like(f"%{node_id}%"))
            .order_by(Quiz.id.desc())
        ).first()
        if not quiz:
            return []
        return _read_questions(db, quiz.id, include_answer=False)
    except Exception:
        return []


@router.post("/attempt/{node_id}")
def submit_quiz_attempt(node_id: int, data: dict, db: Session = Depends(get_db)):
    """逐题 AI 批改，汇总分数，批改后触发记忆提取."""
    try:
        from learning_ext.quiz.service import grade_answer
        from learning_ext.db.engine import engine
        from learning_ext.memory.service import MemoryService
        from learning_ext.memory.provider import SQLiteMemoryProvider
        from learning_ext.memory.extractor import extract_from_quiz_completion

        answers = data.get("answers", []) or []
        time_spent_ms = data.get("time_spent_ms", 0)

        results = []
        correct_count = 0
        for item in answers:
            qid = item.get("question_id") or item.get("id")
            user_answer = item.get("user_answer", "")
            attempt = grade_answer(
                db,
                question_id=qid,
                user_answer=str(user_answer),
                user_id="default",
                response_time_ms=time_spent_ms,
            )
            # 读取题目信息用于记忆提取
            q = db.get(QuizQuestion, qid)
            results.append({
                "question_id": qid,
                "stem": q.stem if q else "",
                "correct": attempt.is_correct,
                "feedback": attempt.feedback,
            })
            if attempt.is_correct:
                correct_count += 1

        total = len(results)
        score = round(correct_count / total * 100) if total else 0

        # 触发记忆提取（把错题写入长期记忆）
        try:
            svc = MemoryService(SQLiteMemoryProvider(engine))
            extract_from_quiz_completion(svc, "default", results)
        except Exception as e:
            __import__("logging").getLogger(__name__).warning("测验记忆提取失败: %s", e)

        return {
            "id": int(datetime.utcnow().timestamp()),
            "node_id": node_id,
            "score": score,
            "max_score": 100,
            "correct_count": correct_count,
            "total_questions": total,
            "time_spent_ms": time_spent_ms,
            "feedback": f"答对 {correct_count}/{total} 题",
            "created_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批改失败: {str(e)}")


@router.get("/history/{node_id}")
@router.get("/history/{node_id}/")
def get_quiz_history(node_id: int, limit: int = 5, db: Session = Depends(get_db)):
    """读取某节点最近的真实作答历史."""
    try:
        attempts = db.exec(
            select(QuizAttempt)
            .join(QuizQuestion, QuizAttempt.question_id == QuizQuestion.id)
            .where(QuizQuestion.node_id == node_id)
            .order_by(QuizAttempt.id.desc())
            .limit(limit)
        ).all()
        return [
            {
                "question_id": a.question_id,
                "user_answer": a.user_answer,
                "is_correct": a.is_correct,
                "feedback": a.feedback,
                "error_type": a.error_type,
                "reviewed_at": a.reviewed_at.isoformat() if a.reviewed_at else None,
            }
            for a in attempts
        ]
    except Exception:
        return []


def _read_questions(db: Session, quiz_id: int, *, include_answer: bool = False) -> list:
    """读取 quiz 关联题目."""
    questions = db.exec(
        select(QuizQuestion).where(QuizQuestion.quiz_id == quiz_id)
    ).all()
    out = []
    for q in questions:
        item = {
            "question_id": q.id,
            "node_id": q.node_id,
            "qtype": q.qtype,
            "stem": q.stem,
            "options": q.options,
            "explanation": q.explanation,
            "difficulty": q.difficulty,
        }
        if include_answer:
            item["answer"] = q.answer
        out.append(item)
    return out
