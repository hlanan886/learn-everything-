from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Float, Boolean, Index
from sqlalchemy.orm import relationship

from .base import Base


class Card(Base):
    """FSRS 复习卡片"""

    __tablename__ = "le_card"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True, nullable=False)
    node_id = Column(Integer, ForeignKey("le_knode.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("le_project.id"), nullable=False, index=True)
    front = Column(String, nullable=False)
    back = Column(String, nullable=False)
    card_type = Column(String, default="basic")
    stability = Column(Float, default=0.0)
    difficulty = Column(Float, default=0.0)
    last_review = Column(DateTime, nullable=True)
    next_review = Column(DateTime, nullable=True)
    reps = Column(Integer, default=0)
    step = Column(Integer, default=0)
    state = Column(Integer, default=0)
    due_order = Column(Integer, default=0)
    suspended = Column(Boolean, default=False)
    created_at = Column(DateTime, nullable=True)

    # 多对一：Card -> KnowledgeNode
    node = relationship("KnowledgeNode")
    # 多对一：Card -> LearningProject
    project = relationship("LearningProject")
    # 一对多：ReviewLog
    review_logs = relationship("ReviewLog", cascade="all, delete-orphan")

    def __init__(self, user_id: str, node_id: int, project_id: int, front: str, back: str,
                 card_type: str = "basic", stability: float = 0.0, difficulty: float = 0.0,
                 next_review=None):
        self.user_id = user_id
        self.node_id = node_id
        self.project_id = project_id
        self.front = front
        self.back = back
        self.card_type = card_type
        self.stability = stability
        self.difficulty = difficulty
        self.last_review = None
        self.next_review = next_review or datetime.utcnow() if 'datetime' in globals() else None
        self.reps = 0
        self.step = 0
        self.state = 0
        self.due_order = 0
        self.suspended = False
        from datetime import datetime
        self.created_at = datetime.utcnow()
