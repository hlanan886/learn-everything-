from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship

from .base import Base


class Note(Base):
    """知识点的学习笔记"""

    __tablename__ = "le_note"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, default="default", index=True)
    node_id = Column(Integer, ForeignKey("le_knode.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("le_project.id"), nullable=False, index=True)
    content = Column(String, default="")
    selection = Column(String, default="")
    created_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=True)

    # 多对一：Note -> KnowledgeNode
    node = relationship("KnowledgeNode")
    # 多对一：Note -> LearningProject
    project = relationship("LearningProject")

    def __init__(self, node_id: int, project_id: int, user_id: str = "default", content: str = "", selection: str = ""):
        self.node_id = node_id
        self.project_id = project_id
        self.user_id = user_id
        self.content = content
        self.selection = selection
        from datetime import datetime
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
