from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship

from .base import Base


class Task(Base):
    """实操/环境任务"""

    __tablename__ = "le_task"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("le_project.id"), nullable=False, index=True)
    node_id = Column(Integer, ForeignKey("le_knode.id"))
    title = Column(String, nullable=False)
    description = Column(String, default="")
    task_type = Column(String, default="practice")
    status = Column(String, default="pending")
    output = Column(String, default="")
    created_at = Column(DateTime, nullable=True)

    # 多对一：Task -> LearningProject
    project = relationship("LearningProject")
    # 多对一：Task -> KnowledgeNode (one-way, no back_populate)
    node = relationship("KnowledgeNode")

    def __init__(self, project_id: int, title: str, description: str = "", task_type: str = "practice",
                 status: str = "pending", node_id: int = None, output: str = ""):
        self.project_id = project_id
        self.title = title
        self.description = description
        self.task_type = task_type
        self.status = status
        self.node_id = node_id
        self.output = output
        from datetime import datetime
        self.created_at = datetime.utcnow()
