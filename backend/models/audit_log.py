from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Float
from sqlalchemy.orm import relationship

from .base import Base


class AuditLog(Base):
    """内容审计记录（账本）"""

    __tablename__ = "le_audit_log"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, default="default", index=True)
    project_id = Column(Integer, ForeignKey("le_project.id"))
    node_id = Column(Integer, ForeignKey("le_knode.id"))
    audit_type = Column(String, nullable=False)  # content|roadmap
    score = Column(Float, nullable=True)
    summary = Column(String, default="")
    full_report = Column(String, default="")
    created_at = Column(DateTime, nullable=True)

    def __init__(self, user_id: str = "default", project_id: int = None, node_id: int = None,
                 audit_type: str = "content", score: float = None, summary: str = "",
                 full_report: str = ""):
        self.user_id = user_id
        self.project_id = project_id
        self.node_id = node_id
        self.audit_type = audit_type
        self.score = score
        self.summary = summary
        self.full_report = full_report
        from datetime import datetime
        self.created_at = datetime.utcnow()
