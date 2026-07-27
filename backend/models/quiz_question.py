from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship

from .base import Base


class QuizQuestion(Base):
    """测验题目"""

    __tablename__ = "le_quiz_question"

    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("le_quiz.id"), nullable=False, index=True)
    node_id = Column(Integer, ForeignKey("le_knode.id"))
    qtype = Column(String, nullable=False)
    stem = Column(String, nullable=False)
    options = Column(JSON, default="[]")  # 选项 JSON (选择题)
    answer = Column(String, nullable=False)
    explanation = Column(String, default="")
    difficulty = Column(Integer, default=3)

    # 多对一：QuizQuestion -> Quiz
    quiz = relationship("Quiz")
    # 多对一：QuizQuestion -> KnowledgeNode
    node = relationship("KnowledgeNode")
    # 一对多：QuizAttempt
    attempts = relationship("QuizAttempt", cascade="all, delete-orphan")

    def __init__(self, quiz_id: int, node_id: int = None, qtype: str = "choice", stem: str = "",
                 answer: str = "", explanation: str = "", difficulty: int = 3, options: list = None):
        self.quiz_id = quiz_id
        self.node_id = node_id
        self.qtype = qtype
        self.stem = stem
        self.answer = answer
        self.explanation = explanation
        self.difficulty = difficulty
        self.options = options or []
        from datetime import datetime
        # created_at is not directly set here; handled by Quiz creation
