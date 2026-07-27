"""LLM chat service for streaming responses.

TASK-09: Chat Streaming - exclusive ownership of this file.
Provides streaming chat interface using OpenAI/DeepSeek APIs.
All functions accept db: Session as first parameter when needed.
"""

from __future__ import annotations

import logging
import asyncio
from typing import Optional, AsyncIterator, Dict, Any

from pydantic import BaseModel

# LLM client
from learning_ext.llm.client import get_llm


logger = logging.getLogger(__name__)


class ChatMessage(BaseModel):
    """Chat message structure."""
    role: str  # "user" or "assistant"
    content: str


class ChatContext(BaseModel):
    """Conversation context for a node."""
    node_id: int
    project_id: int
    title: str
    description: Optional[str] = None
    history: list[ChatMessage] = None


async def chat_with_streaming(
    node_id: int,
    query: str,
    user_id: str = "default",
    db: Optional[Any] = None,
) -> Iterator[str]:
    """
    Stream LLM response for the given query in context of a node.
    
    Args:
        node_id: The current knowledge node ID
        query: User's question/query
        user_id: User identifier (for personalization/history)
        db: Optional database session for retrieving context
    
    Yields:
        Streaming text chunks (including partial words if supported)
    """
    try:
        # Retrieve node context from DB if provided
        context_text = ""
        if db is not None:
            # This would be implemented in a real scenario
            # to fetch node description and related content
            pass
        
        # Build system prompt based on context
        system_prompt = f"You are a helpful learning assistant. You are discussing: Node #{node_id}"

        # Get LLM client
        client = get_llm()

        # Generate streaming response - using async since function is async
        import asyncio
        try:
            # Try different API patterns based on client capabilities
            if hasattr(client, 'chat_stream') and callable(getattr(client, 'chat_stream')):
                async_stream = client.chat_stream(
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": query},
                    ],
                    stream=True,
                )
                async for chunk in async_stream:
                    content = getattr(chunk, 'content', '') or str(chunk)
                    if content:
                        yield chunk
            elif hasattr(client, 'stream') and callable(getattr(client, 'stream')):
                # Some clients return sync iterator even from async context
                stream_iter = client.stream(
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": query},
                    ],
                    stream=True,
                )
                for chunk in stream_iter:
                    content = getattr(chunk, 'content', '') or str(chunk)
                    if content:
                        yield chunk
            else:
                # Fallback: no streaming available
                yield "[Streaming not supported by this LLM client]"
        except Exception as e:
            logger.error(f"Streaming chat failed for node {node_id}: {e}")
            yield f"❌ Error: {str(e)}"
            
    except Exception as e:
        logger.error(f"Streaming chat failed for node {node_id}: {e}")
        yield f"❌ Error: {str(e)}"


async def build_chat_context(
    node_id: int,
    db: Optional[Any] = None,
) -> ChatContext:
    """Build conversation context for a given node.
    
    In a real implementation, this would retrieve:
    - Node description and content
    - Previous chat history (if persisted)
    - Related knowledge edges/prerequisites
    """
    # Placeholder implementation
    return ChatContext(
        node_id=node_id,
        project_id=1,  # Would be retrieved from DB
        title=f"Node #{node_id}",
        description="",
        history=[],
    )


def get_node_embedding(node_id: int, db: Optional[Any] = None) -> Optional[str]:
    """Get embedding/context summary for a node (used for RAG)."""
    # Implementation would query vector store or generate summary
    return None


