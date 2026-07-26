"""对话会话持久化服务。

表结构:
    le_conversation_session — 一个知识点一条会话
    le_conversation_message — 每条消息一行

用法:
    svc = ConversationService(engine)
    session = svc.create_session(user_id, "chat", project_id, node_id, title)
    svc.add_message(session.id, "user", "Hello")
    messages = svc.resume_session(user_id, project_id, node_id, mode="chat")
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import text
from sqlmodel import Field, Session, SQLModel, select

logger = logging.getLogger(__name__)


# ==================== 数据模型 ====================


class ConversationSession(SQLModel, table=True):
    """对话会话记录"""

    __tablename__ = "le_conversation_session"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    project_id: int = Field(foreign_key="le_project.id", index=True)
    node_id: Optional[int] = Field(default=None, foreign_key="le_knode.id", index=True)
    mode: str = Field(default="chat", description="chat|feynman|socrates")
    title: str = Field(default="", max_length=200)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ConversationMessage(SQLModel, table=True):
    """对话消息记录"""

    __tablename__ = "le_conversation_message"

    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="le_conversation_session.id", index=True)
    role: str = Field(description="user|assistant|system")
    content: str = Field(default="")
    order: int = Field(default=0, description="同 session 内排序")
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ==================== 迁移辅助 ====================


def _ensure_memory_tables(engine) -> None:
    """确保 memory 相关列存在（幂等，依赖表已创建）。"""
    if engine.dialect.name != "sqlite":
        return

    from sqlalchemy import inspect as sa_inspect

    # 只处理可能已存在的表的列补齐
    # 新表由 SQLModel.metadata.create_all() 自动创建，不需要 ALTER TABLE
    migrations = {}  # 暂无需要 backfill 的列
    inspector = sa_inspect(engine)
    tables = set(inspector.get_table_names())
    with engine.begin() as conn:
        for table, columns in migrations.items():
            if table not in tables:
                continue
            existing = {c["name"] for c in inspector.get_columns(table)}
            for col, ddl in columns.items():
                if col not in existing:
                    conn.execute(text(f'ALTER TABLE "{table}" ADD COLUMN "{col}" {ddl}'))
                    logger.info("[memory] 补齐列 %s.%s", table, col)


# ==================== 服务类 ====================


class ConversationService:
    """对话会话持久化服务。

    写操作支持后台线程调用（不阻塞 UI）。
    """

    def __init__(self, engine, *, timeout: float = 5.0):
        self.engine = engine
        self.timeout = timeout

    # ---- 会话 CRUD ----

    def create_session(
        self,
        user_id: str,
        mode: str,
        project_id: int,
        node_id: Optional[int] = None,
        title: str = "",
    ) -> ConversationSession:
        session_obj = ConversationSession(
            user_id=user_id,
            project_id=project_id,
            node_id=node_id,
            mode=mode,
            title=title[:200] if title else "",
        )
        with Session(self.engine) as s:
            s.add(session_obj)
            s.commit()
            s.refresh(session_obj)
        return session_obj

    def get_session(self, session_id: int) -> Optional[ConversationSession]:
        with Session(self.engine) as s:
            return s.get(ConversationSession, session_id)

    def list_sessions(
        self,
        user_id: str,
        project_id: Optional[int] = None,
        mode: Optional[str] = None,
    ) -> list[ConversationSession]:
        stmt = (
            select(ConversationSession)
            .where(ConversationSession.user_id == user_id)
            .order_by(ConversationSession.updated_at.desc())
        )
        if project_id is not None:
            stmt = stmt.where(ConversationSession.project_id == project_id)
        if mode is not None:
            stmt = stmt.where(ConversationSession.mode == mode)
        with Session(self.engine) as s:
            return list(s.exec(stmt).all())

    # ---- 消息 CRUD ----

    def add_message(
        self,
        session_id: int,
        role: str,
        content: str,
    ) -> Optional[ConversationMessage]:
        """添加一条消息。返回创建的 Message 或 None（超时/失败）。"""
        with Session(self.engine) as s:
            stmt = (
                select(ConversationMessage)
                .where(ConversationMessage.session_id == session_id)
                .order_by(ConversationMessage.order.desc())
                .limit(1)
            )
            last = s.exec(stmt).first()
            order = (last.order or 0) + 1 if last else 0

            msg = ConversationMessage(
                session_id=session_id,
                role=role,
                content=content,
                order=order,
            )
            s.add(msg)
            s.commit()
            s.refresh(msg)
            return msg

    def get_messages(
        self,
        session_id: int,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ConversationMessage]:
        stmt = (
            select(ConversationMessage)
            .where(ConversationMessage.session_id == session_id)
            .order_by(ConversationMessage.created_at.asc())
            .offset(offset)
            .limit(limit)
        )
        with Session(self.engine) as s:
            return list(s.exec(stmt).all())

    def resume_session(
        self,
        user_id: str,
        project_id: int,
        node_id: Optional[int] = None,
        mode: str = "chat",
        limit: int = 50,
    ) -> list[dict]:
        """恢复最近一次对话历史，格式为 Gradio chatbot 的 messages 列表。"""
        stmt = (
            select(ConversationSession)
            .where(ConversationSession.user_id == user_id)
            .where(ConversationSession.project_id == project_id)
            .where(ConversationSession.mode == mode)
        )
        if node_id is not None:
            stmt = stmt.where(ConversationSession.node_id == node_id)
        else:
            stmt = stmt.where(ConversationSession.node_id.is_(None))

        stmt = stmt.order_by(ConversationSession.updated_at.desc()).limit(1)

        with Session(self.engine) as s:
            sess = s.exec(stmt).first()
        if not sess:
            return []

        msgs = self.get_messages(sess.id, limit=limit)
        return [
            {"role": m.role, "content": m.content}
            for m in msgs
        ]

    # ---- 异步写入（不阻塞调用方） ----

    def async_add_message(
        self,
        session_id: int,
        role: str,
        content: str,
    ) -> None:
        """后台线程写入消息，超时静默丢弃。"""

        def _worker():
            start = time.monotonic()
            try:
                self.add_message(session_id, role, content)
            except Exception:
                elapsed = time.monotonic() - start
                if elapsed < self.timeout:
                    logger.warning(
                        "[memory] 对话消息写入失败 (%.1fs): %s",
                        elapsed,
                        role,
                        exc_info=True,
                    )

        threading.Thread(
            target=_worker,
            daemon=True,
            name=f"le-conv-{session_id}",
        ).start()

    def async_resume(
        self,
        user_id: str,
        project_id: int,
        node_id: Optional[int] = None,
        mode: str = "chat",
        limit: int = 50,
    ) -> list[dict]:
        """同步查 DB 恢复历史（在 generator 外调用，非异步）。"""
        return self.resume_session(user_id, project_id, node_id, mode, limit)
