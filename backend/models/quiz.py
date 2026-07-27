from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship

from .base import Base


class Quiz(Base):
    """一次测验"""

    __tablename__ = "le_quiz"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("le_project.id"), nullable=False, index=True)
    user_id = Column(String, index=True, nullable=False)
    node_id = Column(Integer, ForeignKey("le_knode.id"))
    title = Column(String, default="")
    quiz_type = Column(String, default="mixed")  # choice|fill|short|practice|mixed
    scope_node_ids = Column(JSON, default="[]")  # 逗号分隔的节点ID列表
    created_at = Column(DateTime, nullable=True)

    # 多对一：Quiz -> LearningProject
    project = relationship("LearningProject")
    # 多对一：Quiz -> KnowledgeNode
    node = relationship("KnowledgeNode")
    # 一对多：QuizQuestion
    questions = relationship("QuizQuestion", cascade="all, delete-orphan")

    def __init__(self, project_id: int, user_id: str, node_id: int = None, title: str = "",
                 quiz_type: str = "mixed", scope_node_ids: list = None):
        self.project_id = project_id
        self.user_id = user_id
        self.node_id = node_id
        self.title = title
        self.quiz_type = quiz_type
        self.scope_node_ids = scope_node_ids or []
        from datetime import datetime
        self.created_at = datetime.utcnow()
