"""Chat streaming API routes using SSE (Server-Sent Events).

TASK-09: Chat Streaming - exclusive ownership.
Handles streaming responses from LLM to client via SSE.
"""

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse
from typing import AsyncIterator
from sqlalchemy.orm import Session
import logging

from backend.deps import get_db
from backend.services import llm_service

logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/chat",
    tags=["chat"],
    responses={404: {"description": "Not found"}},
)


async def stream_response(node_id: int, query: str, db: Session) -> AsyncIterator[str]:
    """Generator that yields chat response chunks."""
    async for chunk in llm_service.chat_with_streaming(node_id, query, db=db):
        yield f"data: {chunk}\n\n"


@router.get("/stream/{node_id}", name="chat_stream")
async def chat_stream(
    node_id: int,
    query: str,
    user_id: str = Header(default="default"),
    db: Session = Depends(get_db),
):
    """SSE endpoint for streaming chat responses with a node context.
    
    Args:
        node_id: The knowledge node ID for context
        query: User's question/query
        user_id: User identifier (from header)
        db: Database session
    
    Returns:
        Streaming response with text/event-stream content type
    
    Query Parameters:
        query - The user's question (required)
    
    Example:
        GET /api/chat/stream/1?query=What is this about?
    
    Raises:
        HTTPException: If node doesn't exist or other errors occur
    """
    try:
        # Validate node exists (simplified - should check in real implementation)
        if node_id <= 0:
            raise HTTPException(status_code=400, detail="Invalid node ID")
        
        # Check if query parameter is provided
        if not query or len(query.strip()) == 0:
            raise HTTPException(status_code=400, detail="Query parameter is required")
        
        # Create streaming response
        return StreamingResponse(
            stream_response(node_id, query, db),
            media_type="text/event-stream"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat streaming failed for node {node_id}: {e}")
        raise HTTPException(status_code=500, detail="Chat service unavailable")
