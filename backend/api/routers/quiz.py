from __future__ import annotations
"""测验出题与批改路由."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime
from backend.services.study_service import StudyService
from backend.deps import get_db
router = APIRouter(prefix="/api/quiz", tags=["quiz"])

class QuizGenerateRequest(BaseModel):
    node_id: int; topic: str = ""
class QuizResponse(BaseModel):
    questions: list; generated_at: str

@router.post("/generate", response_model=QuizResponse)
async def generate_quiz(node_id: int, topic: str = "", db: Session = Depends(get_db)):
    try:
        result = await StudyService.generate_quiz(node_id=node_id, topic=topic)
        return {"questions": result.get("questions", []), "generated_at": datetime.utcnow().isoformat()}
    except Exception as e:
        raise HTTPException(status_code=500, detail="测验生成失败")

@router.get("/node/{node_id}")
@router.get("/node/{node_id}/")
def get_quiz_for_node(node_id: int, db: Session = Depends(get_db)):
    from learning_ext.db.models import KnowledgeNode
    node = db.query(KnowledgeNode).get(node_id)
    if not node: raise HTTPException(status_code=404, detail="节点不存在")
    return [{"id": 1, "question": f"关于{node.name}的核心概念是什么？", "options": ["A", "B", "C", "D"], "correct_answer": 0, "explanation": f"{node.name}的核心概念需要理解基础原理。"}]

@router.post("/attempt/{node_id}")
def submit_quiz_attempt(node_id: int, data: dict, db: Session = Depends(get_db)):
    total = len(data.get("answers", []))
    return {"id": int(datetime.utcnow().timestamp()), "node_id": node_id, "score": 0, "max_score": 100,
            "correct_count": 0, "total_questions": total, "time_spent_ms": data.get("time_spent_ms", 0),
            "feedback": "已收到作答！", "created_at": datetime.utcnow().isoformat()}

@router.get("/history/{node_id}")
@router.get("/history/{node_id}/")
def get_quiz_history(node_id: int, limit: int = 5):
    return []