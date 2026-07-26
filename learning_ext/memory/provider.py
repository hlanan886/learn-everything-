"""长期记忆 Provider 抽象接口 + SQLite 实现。

设计对标 Mem0 SDK API，当前只有 SQLiteMemoryProvider 一个实现。
未来可加 Mem0Provider(MemoryProvider) 切换，调用方零改动。
"""

from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlmodel import Field, Session, SQLModel, select

from learning_ext.memory.conversation import ConversationService

logger = logging.getLogger(__name__)

# 记忆类别及其默认过期天数
CATEGORY_EXPIRY = {
    "profile": None,  # 永不过期
    "error_pattern": 90,
    "preference": 90,
    "conversation_state": 7,
}


class Memory(SQLModel, table=True):
    """长期记忆存储表"""

    __tablename__ = "le_memory"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    category: str = Field(default="profile", index=True)
    source: str = Field(default="extractor", description="extractor|manual|inferred")
    content: str = Field(default="")
    metadata_json: str = Field(default="{}", description="JSON: project_id, node_ids, confidence")
    confidence: float = Field(default=0.5, description="置信度 0-1")
    seen_count: int = Field(default=1, description="出现次数")
    expires_at: Optional[datetime] = Field(default=None)
    last_seen_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MemoryItem(dict):
    """记忆条目，支持属性访问。"""

    def __init__(self, **kwargs):
        super().__init__(kwargs)

    @property
    def id(self) -> int:
        return self.get("id")

    @property
    def user_id(self) -> str:
        return self.get("user_id", "")

    @property
    def category(self) -> str:
        return self.get("category", "")

    @property
    def content(self) -> str:
        return self.get("content", "")

    @property
    def confidence(self) -> float:
        return self.get("confidence", 0.5)

    @property
    def seen_count(self) -> int:
        return self.get("seen_count", 1)

    @property
    def metadata(self) -> dict:
        raw = self.get("metadata_json", "{}")
        if isinstance(raw, str):
            try:
                return json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                return {}
        return raw or {}


class MemoryProvider(ABC):
    """记忆提供者抽象接口（对标 Mem0 SDK）。"""

    @abstractmethod
    def add(self, user_id: str, memories: list[dict]) -> None:
        """批量添加/更新记忆。"""

    @abstractmethod
    def get(
        self,
        user_id: str,
        search_query: Optional[str] = None,
        limit: int = 10,
    ) -> list[MemoryItem]:
        """获取用户记忆列表，可选按关键词过滤。"""

    @abstractmethod
    def search(
        self,
        user_id: str,
        query: str,
        limit: int = 5,
    ) -> list[MemoryItem]:
        """全文检索记忆（SQLite LIKE）。"""

    @abstractmethod
    def update(
        self,
        user_id: str,
        memory_id: int,
        content: str,
    ) -> Optional[MemoryItem]:
        """手动编辑记忆内容。"""

    @abstractmethod
    def delete(self, user_id: str, memory_id: int) -> bool:
        """删除单条记忆。"""

    @abstractmethod
    def cleanup_expired(self, user_id: str) -> int:
        """清理过期记忆，返回删除数量。"""


class SQLiteMemoryProvider(MemoryProvider):
    """基于 SQLite 的记忆持久化实现。"""

    def __init__(self, engine, conversation_svc: Optional[ConversationService] = None):
        self.engine = engine
        self.conversation_svc = conversation_svc

    # ---- 内部辅助 ----

    def _row_to_item(self, row) -> MemoryItem:
        """DB row → MemoryItem dict."""
        meta = row.metadata_json or "{}"
        return MemoryItem(
            id=row.id,
            user_id=row.user_id,
            category=row.category,
            source=row.source,
            content=row.content,
            metadata_json=meta,
            confidence=row.confidence,
            seen_count=row.seen_count,
            expires_at=row.expires_at.isoformat() if row.expires_at else None,
            last_seen_at=row.last_seen_at.isoformat() if row.last_seen_at else None,
            created_at=row.created_at.isoformat() if row.created_at else None,
            updated_at=row.updated_at.isoformat() if row.updated_at else None,
        )

    def _merge_memory(
        self,
        s: Session,
        existing: MemoryItem,
        new_content: str,
        new_confidence: float,
        category: str,
        metadata: dict,
    ) -> None:
        """合并新旧记忆（置信度平均 + seen_count++）。"""
        existing.confidence = (existing.confidence + new_confidence) / 2
        existing.seen_count += 1
        existing.content = new_content
        existing.metadata_json = json.dumps(metadata, ensure_ascii=False)
        existing.last_seen_at = datetime.now(timezone.utc)
        # 计算过期时间
        expiry_days = CATEGORY_EXPIRY.get(category)
        if expiry_days is not None:
            existing.expires_at = existing.last_seen_at + timedelta(days=expiry_days)
        s.add(existing)

    # ---- Provider 接口实现 ----

    def add(self, user_id: str, memories: list[dict]) -> None:
        """批量添加/更新记忆。

        Args:
            user_id: 用户 ID
            memories: [{"content", "category", "confidence", "source", "metadata"}, ...]
        """
        if not memories:
            return

        with Session(self.engine) as s:
            for mem in memories:
                content = mem.get("content", "").strip()
                if not content:
                    continue

                category = mem.get("category", "profile")
                confidence = float(mem.get("confidence", 0.8))
                source = mem.get("source", "extractor")
                metadata = mem.get("metadata", {})

                # 查找是否已有同 category + 相似 content 的记忆
                stmt = (
                    select(Memory)
                    .where(Memory.user_id == user_id)
                    .where(Memory.category == category)
                )
                # 简单去重：content 包含第一个关键词
                keywords = content.split()[:3]
                if keywords:
                    stmt = stmt.where(
                        Memory.content.contains(keywords[0])
                    )

                existing_list = list(s.exec(stmt).all())
                if existing_list:
                    existing = self._row_to_item(existing_list[0])
                    self._merge_memory(s, existing, content, confidence, category, metadata)
                else:
                    # 新建
                    now = datetime.now(timezone.utc)
                    expiry_days = CATEGORY_EXPIRY.get(category)
                    expires_at = (
                        now + timedelta(days=expiry_days) if expiry_days else None
                    )
                    m = Memory(
                        user_id=user_id,
                        category=category,
                        source=source,
                        content=content,
                        metadata_json=json.dumps(metadata, ensure_ascii=False),
                        confidence=confidence,
                        seen_count=1,
                        expires_at=expires_at,
                        last_seen_at=now,
                        created_at=now,
                        updated_at=now,
                    )
                    s.add(m)
            s.commit()

    def get(
        self,
        user_id: str,
        search_query: Optional[str] = None,
        limit: int = 10,
    ) -> list[MemoryItem]:
        now = datetime.now(timezone.utc)
        stmt = (
            select(Memory)
            .where(Memory.user_id == user_id)
            .where(Memory.expires_at.is_(None) | Memory.expires_at > now)
        )
        if search_query:
            stmt = stmt.where(Memory.content.contains(search_query))
        stmt = stmt.order_by(Memory.seen_count.desc()).limit(limit)

        with Session(self.engine) as s:
            return [self._row_to_item(m) for m in s.exec(stmt).all()]

    def search(
        self,
        user_id: str,
        query: str,
        limit: int = 5,
    ) -> list[MemoryItem]:
        now = datetime.now(timezone.utc)
        stmt = (
            select(Memory)
            .where(Memory.user_id == user_id)
            .where(Memory.expires_at.is_(None) | Memory.expires_at > now)
            .where(Memory.content.contains(query))
            .order_by(
                (Memory.seen_count * Memory.confidence).desc()
            )
            .limit(limit)
        )
        with Session(self.engine) as s:
            return [self._row_to_item(m) for m in s.exec(stmt).all()]

    def update(
        self,
        user_id: str,
        memory_id: int,
        content: str,
    ) -> Optional[MemoryItem]:
        with Session(self.engine) as s:
            m = s.get(Memory, memory_id)
            if not m or m.user_id != user_id:
                return None
            m.content = content
            m.updated_at = datetime.now(timezone.utc)
            s.commit()
            s.refresh(m)
            return self._row_to_item(m)

    def delete(self, user_id: str, memory_id: int) -> bool:
        with Session(self.engine) as s:
            m = s.get(Memory, memory_id)
            if not m or m.user_id != user_id:
                return False
            s.delete(m)
            s.commit()
            return True

    def cleanup_expired(self, user_id: str) -> int:
        now = datetime.now(timezone.utc)
        stmt = select(Memory).where(
            Memory.user_id == user_id,
            Memory.expires_at.isnot(None),
            Memory.expires_at <= now,
        )
        with Session(self.engine) as s:
            expired = list(s.exec(stmt).all())
            for m in expired:
                s.delete(m)
            if expired:
                s.commit()
            return len(expired)
