from __future__ import annotations

"""RAG 检索路由."""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, UploadFile, File, Form, Query
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import asyncio
import uuid
import os
import logging
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)

from backend.deps import get_current_user
from backend.services.rag_service import (
    RAGService, UploadResult, RagDocument, VectorIndexStatus
)

router = APIRouter(prefix="/api/rag", tags=["rag"])

def get_rag_service() -> RAGService:
    from backend.services.rag_service import get_default_rag_service
    return get_default_rag_service(
        persist_dir=os.getenv("RAG_PERSIST_DIR", "./chroma_db"),
        embedding_model=os.getenv("RAG_EMBEDDING_MODEL", "text-embedding-ada-002"),
        max_file_size_mb=int(os.getenv("RAG_MAX_FILE_SIZE_MB", "15"))
    )

@router.post("/upload/file", response_model=Dict[str, Any], status_code=202)
async def upload_file(
    file: UploadFile = File(...),
    filename: Optional[str] = Form(None),
    file_type: Optional[str] = Form(None),
    service: RAGService = Depends(get_rag_service),
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    """用户上传单个文件到 RAG 向量库（异步处理）."""
    safe_dir = Path("./temp_uploads").resolve()
    safe_dir.mkdir(parents=True, exist_ok=True)

    unique_filename = f"{uuid.uuid4()}_{filename or file.filename}"
    file_path = safe_dir / unique_filename

    try:
        contents = await file.read()
        with open(file_path, "wb") as f:
            f.write(contents)

        async def upload_async():
            result = await service.upload_file(
                str(file_path),
                file_type=file_type,
            )
            try:
                file_path.unlink()
            except:
                pass
            return result

        background_tasks.add_task(upload_async)

        return {
            "success": True,
            "message": f"文件 '{file.filename}' 已接收，正在后台处理...",
            "file_count": 1,
            "document_count": 0,
            "file_ids": [],
            "task_id": str(uuid.uuid4())
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")

@router.post("/load/directory", response_model=UploadResult)
async def load_directory(
    directory: str,
    service: RAGService = Depends(get_rag_service),
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    """从目录批量加载文档."""
    target_dir = Path(directory).resolve()

    async def load_async():
        return await service.load_directory(str(target_dir))

    return await load_async()

@router.post("/search", response_model=List[RagDocument])
async def search(
    query: str = Query(..., description="搜索查询文本"),
    top_k: int = Query(3, le=10, description="返回结果数量"),
    file_type: Optional[str] = Query(None, description="按文件类型过滤"),
    source: Optional[str] = Query(None, description="按源文件过滤"),
    service: RAGService = Depends(get_rag_service),
):
    """RAG 语义搜索."""
    try:
        results = service.search(
            query=query,
            top_k=top_k,
            filter_file_type=file_type,
            filter_source=source
        )
        return results
    except Exception as e:
        logger.error("搜索错误: %s", e)
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")

@router.get("/status", response_model=VectorIndexStatus)
async def get_index_status(service: RAGService = Depends(get_rag_service)):
    """获取向量索引状态."""
    return service.get_status()


@router.get("/files")
async def list_files(service: RAGService = Depends(get_rag_service)):
    """列出已入库文件（聚合去重）."""
    return service.list_files()

@router.post("/reset", response_model=Dict[str, Any])
async def reset_index(service: RAGService = Depends(get_rag_service)):
    """重置向量索引."""
    success = await service.reset_index()
    return {"success": success, "message": "索引已重置" if success else "重置失败"}

@router.get("/health")
async def rag_health_check(service: RAGService = Depends(get_rag_service)):
    """RAG 服务健康检查."""
    try:
        status = service.get_status()
        return {
            "status": "healthy",
            "index_count": status.doc_count,
            "persist_dir": status.persist_dir,
            "embedding_model": status.embedding_model,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

