"""Main application entry point.

FastAPI application with CORS middleware and health check endpoint.
Routes are registered directly here to avoid circular imports.
"""

import sys
import os

# Ensure we can import from the backend directory as a package
if __name__ == "__main__":
    package_dir = os.path.dirname(os.path.abspath(__file__))
    if package_dir not in sys.path:
        sys.path.insert(0, package_dir)

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Import settings directly
try:
    from config import settings
except ImportError:
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from config import settings

# Create app instance
app = FastAPI(
    title="Learning Engine Refactoring API",
    version="1.0.0",
)


# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 健康检查端点
@app.get("/health")
def health_check() -> dict:
    """返回健康检查状态。

    Returns:
        dict: 包含 status 字段的字典
    """
    return {"status": "healthy"}


# ===== Register all API routes directly to avoid circular imports =====
from fastapi import APIRouter

# Create API router
api_router = APIRouter(prefix="/api", tags=["api"])

# Use absolute imports with full package name
# When running as module, we're inside the backend package
try:
    from backend.api.routers import projects
    api_router.include_router(projects.router, prefix="/projects")

    from backend.api.routers import nodes
    api_router.include_router(nodes.router, prefix="/nodes")

    from backend.api.routers import study
    api_router.include_router(study.router, prefix="/workbench")

    from backend.api.routers import quiz
    api_router.include_router(quiz.router, prefix="/quiz")

    from backend.api.routers import auth
    api_router.include_router(auth.router, prefix="/auth")

    from backend.api.routers import memories
    api_router.include_router(memories.router, prefix="/memories")

    from backend.api.routers import chat
    api_router.include_router(chat.router, prefix="/chat")

    from backend.api.routers import review
    api_router.include_router(review.router, prefix="/review")
except ImportError as e:
    print(f"Failed to import routers: {e}", file=sys.stderr)
    raise

# Include the main API router in the app
app.include_router(api_router)
