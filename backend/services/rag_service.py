"""RAG Service - 使用 langchain + chromadb，不依赖 Kotaemon."""

from __future__ import annotations

import os
import uuid
import logging
import hashlib
import asyncio
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional, Set

from pydantic import BaseModel

logger = logging.getLogger(__name__)

# LangChain 导入 - 兼容不同版本的 langchain_community
try:
    # 在较新的 langchain-community 中，loader 分散在子模块中
    from langchain_community.document_loaders import (
        DirectoryLoader,
    )
    from langchain_community.document_loaders.pdf import PyPDFLoader
    from langchain_community.document_loaders.text import TextLoader
    from langchain_community.document_loaders.directory import DirectoryLoader
    from langchain_community.document_loaders.base import BaseLoader

    # Try to import MarkdownFileLoader (old name), fallback to UnstructuredMarkdownLoader
    try:
        from langchain_community.document_loaders import MarkdownFileLoader
    except ImportError:
        from langchain_community.document_loaders.markdown import UnstructuredMarkdownLoader
        # Use UnstructuredMarkdownLoader as MarkdownFileLoader
        MarkdownFileLoader = UnstructuredMarkdownLoader
        logger.warning("使用 UnstructuredMarkdownLoader 作为 MarkdownFileLoader 的替代")

    # Try to import DocxLoader, if not available, define a fallback
    try:
        from langchain_community.document_loaders import DocxLoader
    except ImportError:
        from langchain_community.document_loaders.word_document import Docx2txtLoader as DocxLoader
        logger.warning("使用 Docx2txtLoader 作为 DocxLoader 的替代")

    from langchain_text_splitters import RecursiveCharacterTextSplitter
    from langchain_openai import OpenAIEmbeddings
    from langchain_community.vectorstores import Chroma
    from langchain_core.documents import Document
except ImportError as e:
    logger.error("LangChain 导入失败: %s", e)
    raise


class DocumentMetadata(BaseModel):
    """文档元数据."""
    file_name: str
    file_path: str
    file_type: str
    chunk_id: int
    page_number: int = 0
    section_title: str = ""
    source: str = ""


class RagDocument(BaseModel):
    """检索到的文档片段，包含高亮和引用信息."""
    page_content: str
    metadata: Dict[str, Any]
    highlight: str = ""  # 查询文本高亮匹配部分
    relevance_score: float = 0.0


class UploadResult(BaseModel):
    success: bool
    message: str
    file_count: int
    document_count: int
    file_ids: List[str]  # 文件的唯一标识列表


class VectorIndexStatus(BaseModel):
    index_id: str
    doc_count: int
    created_at: str
    persist_dir: str
    embedding_model: str


class RAGService:
    """基于 langchain + chromadb 的 RAG 服务，支持文件覆盖、元数据过滤."""

    def __init__(
        self,
        persist_dir: str = "./chroma_db",
        embedding_model: str = "text-embedding-ada-002",
        max_file_size_mb: int = 15,
        chunk_size: int = 1000,
        chunk_overlap: int = 100
    ):
        self.persist_dir = Path(persist_dir).absolute()
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.embedding_model = embedding_model
        self.max_file_size_mb = max_file_size_mb
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.vector_store = None
        self.embeddings = None
        self._file_metadata: Dict[str, Dict[str, Any]] = {}  # 跟踪已上传的文件（用于覆盖策略）
        self._lock = asyncio.Lock()  # 防止并发写入冲突

    def _calculate_file_hash(self, file_path: str) -> str:
        """计算文件的 MD5 hash 用于唯一标识."""
        hash_md5 = hashlib.md5()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception:
            return str(uuid.uuid4())

    def _init_embeddings(self):
        if self.embeddings is None:
            from langchain_openai import OpenAIEmbeddings
            self.embeddings = OpenAIEmbeddings(model=self.embedding_model)

    def _get_or_create_vector_store(self):
        self._init_embeddings()

        if self.vector_store is None:
            try:
                self.vector_store = Chroma(
                    persist_directory=str(self.persist_dir),
                    embedding_function=self.embeddings,
                    collection_name="learning_rag"
                )
                # 测试连接
                self.vector_store.similarity_search("test", k=1)
            except Exception as e:
                logger.error("创建向量库失败: %s", e)
                # 尝试重建损坏的集合
                self.vector_store = Chroma(
                    persist_directory=str(self.persist_dir),
                    embedding_function=self.embeddings,
                    collection_name="learning_rag",
                    allow_dangerous_recreation=True
                )
        return self.vector_store

    async def upload_file(
        self,
        file_path: str,
        file_type: Optional[str] = None
    ) -> UploadResult:
        """
        上传单个文件到向量库。同名文件会覆盖（删除旧记录后重新索引）。

        Args:
            file_path: 文件路径
            file_type: 可选显式指定文件类型 (pdf, docx, md, txt)

        Returns:
            上传结果统计
        """
        file_obj = Path(file_path).resolve()

        # 检查文件是否存在
        if not file_obj.exists():
            return UploadResult(
                success=False,
                message=f"文件不存在: {file_path}",
                file_count=0,
                document_count=0,
                file_ids=[]
            )

        # 检查文件大小
        file_size_mb = file_obj.stat().st_size / (1024 * 1024)
        if file_size_mb > self.max_file_size_mb:
            return UploadResult(
                success=False,
                message=f"文件过大 ({file_size_mb:.2f}MB)，最大允许 {self.max_file_size_mb}MB",
                file_count=0,
                document_count=0,
                file_ids=[]
            )

        # 推断文件类型
        if file_type is None:
            suffix = file_obj.suffix.lower()
            file_type = suffix.lstrip('.') if suffix else 'txt'

        valid_types = ['pdf', 'docx', 'md', 'txt', 'html']
        if file_type not in valid_types:
            return UploadResult(
                success=False,
                message=f"不支持的文件类型: {file_type}. 支持: {', '.join(valid_types)}",
                file_count=0,
                document_count=0,
                file_ids=[]
            )

        # 计算文件唯一 ID（基于内容 hash，同名不同内容视为新文件）
        file_hash = self._calculate_file_hash(str(file_obj))
        unique_file_id = f"file_{hashlib.sha256(f'{file_path}_{file_hash}'.encode()).hexdigest()[:16]}"

        async with self._lock:
            try:
                # 覆盖策略：如果该文件已存在，先删除旧的记录
                if unique_file_id in self._file_metadata:
                    logger.info("检测到同名内容文件，执行覆盖策略...")
                    vector_store = self._get_or_create_vector_store()
                    try:
                        vector_store.drop()
                        logger.info("已清空旧向量库数据")
                    except Exception as e:
                        logger.warning("删除集合失败: %s，继续上传", e)

                # 选择对应的 loader
                loader_map = {
                    'pdf': PyPDFLoader,
                    'docx': DocxLoader,
                    'txt': TextLoader,
                    'md': MarkdownFileLoader,
                    'html': lambda p: TextLoader(p),  # HTML 简化处理
                }

                loader_cls = loader_map.get(file_type)
                if not loader_cls:
                    loader_cls = TextLoader

                loader = loader_cls(str(file_obj))
                docs = loader.load()

                if not docs:
                    return UploadResult(
                        success=True,
                        message=f"文件 '{file_obj.name}' 已上传但未解析出任何文本内容",
                        file_count=1,
                        document_count=0,
                        file_ids=[unique_file_id]
                    )

                # 分块
                splitter = RecursiveCharacterTextSplitter(
                    chunk_size=self.chunk_size,
                    chunk_overlap=self.chunk_overlap,
                    length_function=len,
                    separators=["\n\n", "\n", " ", ""],
                )
                chunks = splitter.split_documents(docs)

                # 为每个分块添加完整的元数据
                enriched_chunks = []
                for i, chunk in enumerate(chunks):
                    orig_meta = chunk.metadata or {}

                    # 从原始元数据中提取页码和节标题
                    page_num = orig_meta.get('page', 0)
                    if isinstance(page_num, str):
                        try:
                            page_num = int(page_num)
                        except ValueError:
                            page_num = 0

                    section = orig_meta.get('section', '') or orig_meta.get('header', '') or ''

                    new_meta = {
                        **orig_meta,
                        "file_name": file_obj.name,
                        "file_path": str(file_obj),
                        "file_type": file_type,
                        "chunk_id": i,
                        "page_number": page_num,
                        "section_title": section,
                        "file_hash": file_hash,
                        "uploaded_at": datetime.utcnow().isoformat(),
                        "source": file_obj.name,  # 源文件名，用于后期引用
                    }

                    enriched_chunk = Document(
                        page_content=chunk.page_content,
                        metadata=new_meta
                    )
                    enriched_chunks.append(enriched_chunk)

                # 添加到向量库
                vector_store = self._get_or_create_vector_store()
                vector_store.add_documents(enriched_chunks)
                vector_store.persist()

                # 记录文件元数据
                self._file_metadata[unique_file_id] = {
                    "file_path": str(file_obj),
                    "file_type": file_type,
                    "uploaded_at": datetime.utcnow().isoformat(),
                    "chunk_count": len(enriched_chunks)
                }

                logger.info("成功上传文件: %s (%d 个分块)", file_obj.name, len(enriched_chunks))

                return UploadResult(
                    success=True,
                    message=f"成功上传 {file_obj.name} ({len(enriched_chunks)} 个分块已索引)",
                    file_count=1,
                    document_count=len(enriched_chunks),
                    file_ids=[unique_file_id]
                )

            except Exception as e:
                logger.error("上传文件失败: %s", e)
                return UploadResult(
                    success=False,
                    message=f"上传失败: {str(e)}",
                    file_count=0,
                    document_count=0,
                    file_ids=[]
                )

    async def load_directory(
        self,
        directory: str
    ) -> UploadResult:
        """从目录批量加载文档."""
        dir_path = Path(directory).resolve()
        if not dir_path.exists():
            return UploadResult(
                success=False,
                message=f"目录不存在: {directory}",
                file_count=0,
                document_count=0,
                file_ids=[]
            )

        # 收集所有支持的文件
        supported_patterns = [
            ('*.pdf', 'pdf'),
            ('*.docx', 'docx'),
            ('*.ppt', 'pptx'),
            ('*.pptx', 'pptx'),
            ('*.md', 'md'),
            ('*.markdown', 'md'),
            ('*.txt', 'txt'),
            ('*.html', 'html'),
            ('*.htm', 'html'),
        ]

        all_files = []
        for pattern, file_type in supported_patterns:
            found = list(dir_path.glob(pattern)) + list(dir_path.rglob(pattern))
            all_files.extend([(f, file_type) for f in found])

        if not all_files:
            return UploadResult(
                success=False,
                message=f"在 {directory} 中未找到支持的文档文件",
                file_count=0,
                document_count=0,
                file_ids=[]
            )

        logger.info("发现 %d 个文档文件需要处理", len(all_files))

        documents_loaded = []
        files_processed = 0

        for file_path, file_type in all_files:
            try:
                loader_map = {
                    'pdf': PyPDFLoader,
                    'docx': DocxLoader,
                    'pptx': lambda p: TextLoader(p),  # PPT 需要特殊处理
                    'md': MarkdownFileLoader,
                    'txt': TextLoader,
                    'html': lambda p: TextLoader(p),
                }
                loader_cls = loader_map.get(file_type, TextLoader)
                loader = loader_cls(str(file_path))
                docs = loader.load()
                documents_loaded.extend(docs)
                files_processed += 1

            except Exception as e:
                logger.warning("加载文件 %s 失败: %s", file_path.name, e)
                continue

        if not documents_loaded:
            return UploadResult(
                success=False,
                message="未能成功加载任何文档内容",
                file_count=0,
                document_count=0,
                file_ids=[]
            )

        # 分块
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
        )
        chunks = splitter.split_documents(documents_loaded)

        # 添加元数据（来源文件名）
        for i, chunk in enumerate(chunks):
            if not chunk.metadata.get('source'):
                chunk.metadata['source'] = f'doc_{i}'
            chunk.metadata['uploaded_at'] = datetime.utcnow().isoformat()

        # 添加到向量库
        vector_store = self._get_or_create_vector_store()
        vector_store.add_documents(chunks)
        vector_store.persist()

        return UploadResult(
            success=True,
            message=f"成功处理 {files_processed} 个文档文件，共 {len(chunks)} 个分块",
            file_count=files_processed,
            document_count=len(chunks),
            file_ids=[f"dir_{uuid.uuid4().hex[:8]}" for _ in range(files_processed)]
        )

    def search(
        self,
        query: str,
        top_k: int = 3,
        filter_file_type: Optional[str] = None,
        filter_source: Optional[str] = None
    ) -> List[RagDocument]:
        """
        语义搜索，支持通过元数据过滤.

        Args:
            query: 查询文本
            top_k: 返回结果数量
            filter_file_type: 仅返回特定类型的文件（如 'pdf'）
            filter_source: 仅返回特定来源文件（如文件名）

        Returns:
            搜索结果列表
        """
        vector_store = self._get_or_create_vector_store()

        # 构建过滤器条件
        where_clause = {}
        if filter_file_type:
            where_clause["file_type"] = filter_file_type
        if filter_source:
            where_clause["source"] = filter_source

        try:
            if where_clause:
                # Chroma 的 where 条件语法
                results = vector_store.similarity_search_with_score(query, k=top_k, where=where_clause)
            else:
                results = vector_store.similarity_search_with_score(query, k=top_k)

            rag_docs = []
            for doc, score in results:
                # 提取高亮部分
                highlight = self._extract_highlight(doc.page_content, query)

                rag_doc = RagDocument(
                    page_content=doc.page_content,
                    metadata=dict(**doc.metadata),
                    highlight=highlight,
                    relevance_score=float(score)
                )
                rag_docs.append(rag_doc)

            return rag_docs

        except Exception as e:
            logger.error("搜索失败: %s", e)
            raise

    def _extract_highlight(self, text: str, query: str) -> str:
        """提取查询关键词在文本中出现的位置作为高亮提示."""
        if not query or not text:
            return ""

        query_lower = query.lower()
        if query_lower in text.lower():
            idx = text.lower().find(query_lower)
            start = max(0, idx - 50)
            end = min(len(text), idx + len(query) + 50)
            return text[start:end] + "..."

        return text[:150] + "..." if len(text) > 150 else text

    def get_status(self) -> VectorIndexStatus:
        """获取向量索引状态."""
        try:
            vector_store = self._get_or_create_vector_store()
            count = 0
            try:
                count = vector_store.count()
            except AttributeError:
                pass

            return VectorIndexStatus(
                index_id="current",
                doc_count=count,
                created_at=datetime.utcnow().isoformat(),
                persist_dir=str(self.persist_dir),
                embedding_model=self.embedding_model
            )
        except Exception as e:
            logger.error("获取状态失败: %s", e)
            return VectorIndexStatus(
                index_id="error",
                doc_count=0,
                created_at=datetime.utcnow().isoformat(),
                persist_dir=str(self.persist_dir),
                embedding_model=self.embedding_model
            )

    def list_files(self) -> list[dict]:
        """列出已入库文件（从向量库元数据聚合去重）.

        Returns:
            [{"file_name", "file_type", "chunk_count", "uploaded_at"}, ...]
            按 uploaded_at 倒序。
        """
        try:
            vector_store = self._get_or_create_vector_store()
            # 拉取集合元数据（limit 较大以覆盖全部文件）
            data = vector_store.get(include=["metadatas"], limit=100000)
            metas = data.get("metadatas") or []
            # 按 file_name 聚合
            by_file: dict[str, dict] = {}
            for m in metas:
                if not m:
                    continue
                fname = m.get("file_name") or m.get("source") or "未知文件"
                entry = by_file.setdefault(fname, {
                    "file_name": fname,
                    "file_type": m.get("file_type", ""),
                    "chunk_count": 0,
                    "uploaded_at": m.get("uploaded_at", ""),
                })
                entry["chunk_count"] += 1
                if m.get("uploaded_at"):
                    entry["uploaded_at"] = m["uploaded_at"]
            files = list(by_file.values())
            files.sort(key=lambda f: f["uploaded_at"], reverse=True)
            return files
        except Exception as e:
            logger.error("列出文件失败: %s", e)
            return []

    async def reset_index(self) -> bool:
        """重置向量索引（清空所有内容）."""
        async with self._lock:
            try:
                vector_store = self._get_or_create_vector_store()
                vector_store.drop()
                self._file_metadata.clear()
                self.vector_store = None
                return True
            except Exception as e:
                logger.error("重置索引失败: %s", e)
                return False


# 单例实例（供 FastAPI 路由使用）
_default_service: Optional[RAGService] = None

def get_default_rag_service(
    persist_dir: str = "./chroma_db",
    embedding_model: str = "text-embedding-ada-002",
    max_file_size_mb: int = 15,
    chunk_size: int = 1000,
    chunk_overlap: int = 100
) -> RAGService:
    global _default_service
    if _default_service is None:
        _default_service = RAGService(
            persist_dir=persist_dir,
            embedding_model=embedding_model,
            max_file_size_mb=max_file_size_mb,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
    return _default_service
