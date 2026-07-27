from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from .base import Base


class KnowledgeNode(Base):
    """知识图谱节点 (DAG 中的一个知识点)"""

    __tablename__ = "le_knode"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("le_project.id"), nullable=False, index=True)
    code = Column(String, nullable=False)
    title = Column(String, nullable=False)
    description = Column(String, default="")
    stage = Column(String, default="base")
    est_hours = Column(Float, default=2.0)
    difficulty = Column(Integer, default=3)
    mastery = Column(Float, default=0.0)
    status = Column(String, default="pending")
    collection_ids = Column(String, default="")
    created_at = Column(DateTime, nullable=True)

    # 多对一：KnowledgeNode -> LearningProject
    project = relationship("LearningProject")
    # 一对多：KnowledgeEdge 出边 (source = this node)
    out_edges = relationship("KnowledgeEdge", foreign_keys="[KnowledgeEdge.source_id]",
                             cascade="all, delete-orphan")
    # 一对多：KnowledgeEdge 入边 (target = this node)
    in_edges = relationship("KnowledgeEdge", foreign_keys="[KnowledgeEdge.target_id]",
                            cascade="all, delete-orphan")
    # 一对多：KnowledgeNode -> Card
    cards = relationship("Card", cascade="all, delete-orphan")
    # 一对多：KnowledgeNode -> QuizQuestion
    quiz_questions = relationship("QuizQuestion", cascade="all, delete-orphan")
    # 一对多：KnowledgeNode -> ProgressRecord
    progress_records = relationship("ProgressRecord", cascade="all, delete-orphan")
    # 一对多：KnowledgeNode -> Task
    tasks = relationship("Task", cascade="all, delete-orphan")
    # 一对多：KnowledgeNode -> Note
    notes = relationship("Note", cascade="all, delete-orphan")
    # 一对多：KnowledgeNode -> Resource
    resources = relationship("Resource", cascade="all, delete-orphan")

    def __init__(self, project_id: int, code: str, title: str, description: str = "", stage: str = "base",
                 est_hours: float = 2.0, difficulty: int = 3, mastery: float = 0.0, status: str = "pending",
                 collection_ids: str = ""):
        self.project_id = project_id
        self.code = code
        self.title = title
        self.description = description
        self.stage = stage
        self.est_hours = est_hours
        self.difficulty = difficulty
        self.mastery = mastery
        self.status = status
        self.collection_ids = collection_ids
        from datetime import datetime
        self.created_at = datetime.utcnow()
