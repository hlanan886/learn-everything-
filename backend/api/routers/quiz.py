"""Quiz API routes.

Handles generating quizzes, submitting answers, and retrieving results.
This is TASK-06 - API Routes layer, only calls services without business logic.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.deps import get_db
from backend.services import quiz_service
from backend.schemas import quiz


router = APIRouter(
    prefix="/quiz",
    tags=["quiz"],
    responses={404: {"description": "Not found"}},
)


@router.get("/node/{node_id}", response_model=List[quiz.QuizQuestionResponse])
async def get_quiz_questions(
    node_id: int,
    db: Session = Depends(get_db),
):
    """获取指定知识点的测验题目。

    Args:
        node_id: 知识点 ID

    Returns:
        List of QuizQuestionResponse 包含测验题目列表

    Raises:
        HTTPException: 节点不存在时返回 404
    """
    try:
        questions = quiz_service.generate_quiz_for_node(db, node_id, count=5)
        return questions
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成测验失败: {str(e)}")


@router.post("/attempt/{node_id}", response_model=quiz.QuizAttemptResponse)
async def submit_quiz_attempt(
    node_id: int,
    request: quiz.QuizAttemptCreate,
    db: Session = Depends(get_db),
):
    """提交测验答案并获取评分结果。

    Args:
        node_id: 知识点 ID
        request: 包含答案和时间消耗的请求体

    Returns:
        QuizAttemptResponse 包含测验结果和反馈

    Raises:
        HTTPException: 节点不存在或答题无效时返回相应错误码
    """
    try:
        result = quiz_service.grade_attempt(db, node_id, request.answers, request.time_spent_ms)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/history/{node_id}", response_model=List[quiz.QuizAttemptResponse])
async def get_quiz_history(
    node_id: int,
    limit: int = 10,
    db: Session = Depends(get_db),
):
    """获取节点的测验历史。

    Args:
        node_id: 知识点 ID
        limit: 返回的最大记录数

    Returns:
        List of QuizAttemptResponse 包含最近的测验尝试
    """
    try:
        from ..models.quiz_attempt import QuizAttempt
        attempts = db.exec(
            select(QuizAttempt)
            .where(QuizAttempt.node_id == node_id)
            .order_by(QuizAttempt.created_at.desc())
            .limit(limit)
        ).all()
        return attempts
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取历史失败: {str(e)}")
