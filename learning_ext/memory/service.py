"""长期记忆服务层。

提供:
    - build_context_for_chat() — 对话前注入记忆上下文
    - build_context_for_quiz() — 出题前注入薄弱点
    - build_context_for_feynman() — 费曼前注入理解漏洞
"""

from __future__ import annotations

from typing import Optional

from learning_ext.memory.provider import MemoryProvider, MemoryItem


class MemoryService:
    """长期记忆业务逻辑层。

    封装 Provider 调用 + 记忆注入到 prompt。
    """

    def __init__(self, provider: MemoryProvider):
        self.provider = provider

    # ---- 注入 ----

    @staticmethod
    def _format_memories(items: list[MemoryItem]) -> str:
        """格式化记忆为 prompt 片段。"""
        if not items:
            return ""
        lines = ["【你的学习记忆】"]
        for m in items:
            conf_label = "高" if m.confidence > 0.8 else ("中" if m.confidence > 0.5 else "低")
            lines.append(f"- [{conf_label}] {m.content}")
        return "\n".join(lines)

    def build_context_for_chat(
        self,
        user_id: str,
        *,
        node_title: str = "",
        node_description: str = "",
        max_items: int = 5,
    ) -> str:
        """为 AI 助教对话构建记忆上下文。

        检索 error_pattern + profile，注入 system prompt。
        """
        query = node_title or node_description
        memories = self.provider.search(user_id, query, limit=max_items)
        return self._format_memories(memories)

    def build_context_for_quiz(
        self,
        user_id: str,
        *,
        node_ids: list[int] | None = None,
        max_items: int = 3,
    ) -> str:
        """为测验出题构建记忆上下文。

        检索 error_pattern + preference，针对薄弱点出题。
        """
        all_memories = self.provider.get(user_id, limit=max_items * 3)
        error_patterns = [
            m for m in all_memories if m.category == "error_pattern"
        ]
        return self._format_memories(error_patterns[:max_items])

    def build_context_for_feynman(
        self,
        user_id: str,
        *,
        node_title: str = "",
        max_items: int = 3,
    ) -> str:
        """为费曼对话构建记忆上下文。

        检索 conversation_state + error_pattern。
        """
        all_memories = self.provider.get(user_id, limit=max_items * 2)
        relevant = [
            m
            for m in all_memories
            if m.category in ("conversation_state", "error_pattern")
        ]
        if node_title:
            # 优先包含与当前节点相关的记忆
            relevant.sort(
                key=lambda m: (
                    0 if node_title in m.content or m.content in node_title else 1
                ),
            )
        return self._format_memories(relevant[:max_items])

    # ---- CRUD 快捷方法 ----

    def add(self, user_id: str, memories: list[dict]) -> None:
        self.provider.add(user_id, memories)

    def search(self, user_id: str, query: str, limit: int = 5) -> list[MemoryItem]:
        return self.provider.search(user_id, query, limit)

    def get_all(
        self,
        user_id: str,
        category: Optional[str] = None,
        limit: int = 50,
    ) -> list[MemoryItem]:
        if category:
            return self.provider.get(user_id, search_query=category, limit=limit)
        return self.provider.get(user_id, limit=limit)

    def update(self, user_id: str, memory_id: int, content: str) -> Optional[MemoryItem]:
        return self.provider.update(user_id, memory_id, content)

    def delete(self, user_id: str, memory_id: int) -> bool:
        return self.provider.delete(user_id, memory_id)

    def cleanup_expired(self, user_id: str) -> int:
        return self.provider.cleanup_expired(user_id)
