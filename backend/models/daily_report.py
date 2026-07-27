from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Integer as IntType
from sqlalchemy.orm import relationship

from .base import Base


class DailyReport(Base):
    """学习日报"""

    __tablename__ = "le_daily_report"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True, nullable=False)
    project_id = Column(Integer, ForeignKey("le_project.id"))
    report_date = Column(DateTime, index=True, nullable=False)
    content = Column(String, nullable=False)
    study_minutes = Column(IntType, default=0)
    cards_reviewed = Column(IntType, default=0)
    nodes_progressed = Column(IntType, default=0)
    created_at = Column(DateTime, nullable=True)

    # 多对一：DailyReport -> LearningProject
    project = relationship("LearningProject")

    def __init__(self, user_id: str, project_id: int = None, report_date=None, content: str = "",
                 study_minutes: int = 0, cards_reviewed: int = 0, nodes_progressed: int = 0):
        self.user_id = user_id
        self.project_id = project_id
        self.report_date = report_date
        self.content = content
        self.study_minutes = study_minutes
        self.cards_reviewed = cards_reviewed
        self.nodes_progressed = nodes_progressed
        from datetime import datetime
        if self.report_date is None:
            self.report_date = datetime.utcnow().date()
            # For SQLite Date, need to store as string or handle appropriately
        self.created_at = datetime.utcnow()
