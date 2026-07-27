from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Float
from sqlalchemy.orm import relationship

from .base import Base


class ProgressRecord(Base):
    """掌握度时序记录"""

    __tablename__ = "le_progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True, nullable=False)
    project_id = Column(Integer, ForeignKey("le_project.id"), nullable=False, index=True)
    node_id = Column(Integer, ForeignKey("le_knode.id"))
    metric = Column(String, nullable=False)  # mastery|study_minutes|cards_reviewed|quiz_score
    value = Column(Float, default=0.0)
    recorded_at = Column(DateTime, nullable=True, index=True)

    # 多对一：ProgressRecord -> LearningProject
    project = relationship("LearningProject")
    # 多对一：ProgressRecord -> KnowledgeNode
    node = relationship("KnowledgeNode")

    def __init__(self, user_id: str, project_id: int, node_id: int = None, metric: str = "mastery", value: float = 0.0):
        self.user_id = user_id
        self.project_id = project_id
        self.node_id = node_id
        self.metric = metric
        self.value = value
        from datetime import datetime
        self.recorded_at = datetime.utcnow()
