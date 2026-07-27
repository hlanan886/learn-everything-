from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship

from .base import Base


class KnowledgeEdge(Base):
    """知识图谱边 (依赖关系)：source 依赖 target (先学 target)"""

    __tablename__ = "le_kedge"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("le_project.id"), nullable=False, index=True)
    source_id = Column(Integer, ForeignKey("le_knode.id"), nullable=False)
    target_id = Column(Integer, ForeignKey("le_knode.id"), nullable=False)
    relation = Column(String, default="prerequisite")

    # 多对一：KnowledgeEdge -> LearningProject
    project = relationship("LearningProject")
    # 多对一：KnowledgeEdge -> KnowledgeNode (source)
    source_node = relationship("KnowledgeNode", foreign_keys="[KnowledgeEdge.source_id]")
    # 多对一：KnowledgeEdge -> KnowledgeNode (target)
    target_node = relationship("KnowledgeNode", foreign_keys="[KnowledgeEdge.target_id]")

    def __init__(self, project_id: int, source_id: int, target_id: int, relation: str = "prerequisite"):
        self.project_id = project_id
        self.source_id = source_id
        self.target_id = target_id
        self.relation = relation
