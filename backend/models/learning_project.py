from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship

from .base import Base


class LearningProject(Base):
    """学习项目 (一次选题对应一个项目)"""

    __tablename__ = "le_project"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True, nullable=False)
    title = Column(String, default="", nullable=False)
    topic = Column(String, nullable=False)
    background = Column(String, default="")
    goal = Column(String, default="")
    weekly_hours = Column(Float, default=10.0)
    roadmap_json = Column(String, default="{}")
    status = Column(String, default="active")
    created_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=True)

    # 一对多：LearningProject -> KnowledgeNode
    nodes = relationship("KnowledgeNode", cascade="all, delete-orphan")
    # 一对多：LearningProject -> Task
    tasks = relationship("Task", cascade="all, delete-orphan")
    # 一对多：LearningProject -> Quiz
    quizzes = relationship("Quiz", cascade="all, delete-orphan")
    # 一对多：LearningProject -> ProgressRecord
    progress_records = relationship("ProgressRecord", cascade="all, delete-orphan")
    # 一对多：LearningProject -> DailyReport
    daily_reports = relationship("DailyReport", cascade="all, delete-orphan")

    def __init__(self, user_id: str, title: str, topic: str, background: str = "", goal: str = "",
                 weekly_hours: float = 10.0, roadmap_json: str = "{}", status: str = "active"):
        self.user_id = user_id
        self.title = title
        self.topic = topic
        self.background = background
        self.goal = goal
        self.weekly_hours = weekly_hours
        self.roadmap_json = roadmap_json
        self.status = status
        from datetime import datetime
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
