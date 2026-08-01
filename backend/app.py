"""FastAPI 应用入口."""

from fastapi import FastAPI, APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import os
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="LearnEverything API",
    version="1.0.0",
    description="学习 Agent 后端服务",
    docs_url="/api/docs",  # Updated to be under /api/
    redoc_url=None
)

# CORS 跨域配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://your-production-domain.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 导入路由 - 兼容多种启动方式（python -m, 直接脚本执行等）
try:
    # 相对导入：当作为包模块运行时 (python -m uvicorn app:app)
    from .api.routers import projects, nodes, memories, quiz, study, rag, auth, chat, dashboard, config
except ImportError:
    # 绝对导入：当从父目录路径导入时
    from api.routers import projects, nodes, memories, quiz, study, rag, auth, chat, dashboard, config

# 注册路由（每个路由文件自身已包含 /api/ 前缀，如 /api/projects、/api/memories 等）
app.include_router(auth.router)
app.include_router(config.router)
app.include_router(projects.router)
app.include_router(nodes.router)
app.include_router(memories.router)
app.include_router(quiz.router)
app.include_router(study.router)
app.include_router(rag.router)
app.include_router(chat.router)
app.include_router(dashboard.router)

# 健康检查端点保持在根路径 /
@app.get("/")
def health_check():
    return {
        "status": "healthy",
        "service": "learn-everything-backend",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0"
    }

# 兼容端点：/api/health（用于测试脚本）
@app.get("/api/health")
def api_health_check():
    """API级别的健康检查端点，用于兼容测试脚本"""
    return health_check()


@app.get("/health/deep")
def deep_health():
    """深度健康检查."""
    try:
        from backend.services.rag_service import get_default_rag_service
        service = get_default_rag_service()
        status = service.get_status()
        db_check = "OK"
    except Exception as e:
        db_check = f"FAIL: {str(e)}"

    return {
        "status": "healthy",
        "rag_service": "OK",
        "vector_index": status.index_id,
        "database": db_check,
        "timestamp": datetime.utcnow().isoformat()
    }

@app.on_event("startup")
async def startup_event():
    logger.info("🚀 启动 LearnEverything 后端...")
    # 确保所有数据库表存在（含 memory/conversation 表）
    try:
        from learning_ext.db.engine import ensure_tables
        ensure_tables()
    except Exception as e:
        logger.warning("建表失败: %s", e)
    from backend.services.rag_service import get_default_rag_service
    service = get_default_rag_service()
    logger.info("RAG 服务已初始化 (持久化目录: %s)", service.persist_dir)
    logger.info("✅ 后端启动完成. 访问 http://localhost:8000/api/docs 查看 Swagger API 文档.")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("正在关闭 LearnEverything 后端...")
    from backend.services.study_service import llm_executor
    llm_executor.shutdown()
    logger.info("✅ 后端已关闭.")
