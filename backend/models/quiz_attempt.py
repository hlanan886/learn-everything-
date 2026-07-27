from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Boolean, Float
from sqlalchemy.orm import relationship

from .base import Base


class QuizAttempt(Base):
    """答题记录"""

    __tablename__ = "le_quiz_attempt"

    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("le_quiz_question.id"), nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    user_answer = Column(String, default="")
    is_correct = Column(Boolean, nullable=True)
    feedback = Column(String, default="")
    error_type = Column(String, nullable=True)
    error_detail = Column(String, default="")
    response_time_ms = Column(Integer, nullable=True)
    attempted_at = Column(DateTime, nullable=True)

    # 多对一：QuizAttempt -> QuizQuestion
    question = relationship("QuizQuestion")

    def __init__(self, question_id: int, user_id: str, user_answer: str = "", is_correct: bool = None,
                 feedback: str = "", error_type: str = None, error_detail: str = "",
                 response_time_ms: int = None):
        self.question_id = question_id
        self.user_id = user_id
        self.user_answer = user_answer
        self.is_correct = is_correct
        self.feedback = feedback
        self.error_type = error_type
        self.error_detail = error_detail
        self.response_time_ms = response_time_ms
        from datetime import datetime
        self.attempted_at = datetime.utcnow()
