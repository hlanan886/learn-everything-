from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Float
from sqlalchemy.orm import relationship

from .base import Base


class ReviewLog(Base):
    """复习记录 (FSRS review log)"""

    __tablename__ = "le_reviewlog"

    id = Column(Integer, primary_key=True, index=True)
    card_id = Column(Integer, ForeignKey("le_card.id"), nullable=False, index=True)
    user_id = Column(String, index=True, nullable=False)
    rating = Column(Integer, nullable=False)  # 1:again, 2:hard, 3:good, 4:easy
    state = Column(Integer, nullable=False)  # state before review
    stability = Column(Float, nullable=False)  # stability after review
    difficulty = Column(Float, nullable=False)  # difficulty after review
    reviewed_at = Column(DateTime, nullable=True, index=True)

    # 多对一：ReviewLog -> Card
    card = relationship("Card")

    def __init__(self, card_id: int, user_id: str, rating: int, state: int, stability: float, difficulty: float):
        self.card_id = card_id
        self.user_id = user_id
        self.rating = rating
        self.state = state
        self.stability = stability
        self.difficulty = difficulty
        from datetime import datetime
        self.reviewed_at = datetime.utcnow()
