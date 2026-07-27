from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship

from .base import Base


class Resource(Base):
    """知识点的参考资料"""

    __tablename__ = "le_resource"

    id = Column(Integer, primary_key=True, index=True)
    node_id = Column(Integer, ForeignKey("le_knode.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("le_project.id"), nullable=False, index=True)
    title = Column(String, default="")
    url = Column(String, default="")
    rtype = Column(String, default="doc")  # summary/doc/html/pdf/video/book/article/tool/search
    description = Column(String, default="")
    preview = Column(String, default="")
    source = Column(String, default="ai")
    created_at = Column(DateTime, nullable=True)

    # 多对一：Resource -> KnowledgeNode
    node = relationship("KnowledgeNode")
    # 多对一：Resource -> LearningProject
    project = relationship("LearningProject")

    def __init__(self, node_id: int, project_id: int, title: str = "", url: str = "", rtype: str = "doc",
                 description: str = "", preview: str = "", source: str = "ai"):
        self.node_id = node_id
        self.project_id = project_id
        self.title = title
        self.url = url
        self.rtype = rtype
        self.description = description
        self.preview = preview
        self.source = source
        from datetime import datetime
        self.created_at = datetime.utcnow()
