"""配置管理 - FastAPI 专用配置文件.

支持双模式环境变量命名：
1. 新命名（推荐）: openai_api_key, jwt_secret_key...
2. 旧命名（兼容）: OPENAI_API_KEY, SECRET_KEY...（来自根目录 .env）
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator


class Settings(BaseSettings):
    # ── 核心配置（新命名标准）───────────────────────────────────────
    # 直接从环境变量或回退到空字符串
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "") or os.getenv("openai_api_key", "")
    llm_model_name: str = os.getenv("LLM_MODEL_NAME", "gpt-4o") or os.getenv("llm_model_name", "gpt-4o")
    vector_db_path: str = os.getenv("VECTOR_DB_PATH", "./chroma_db") or os.getenv("vector_db_path", "./chroma_db")

    # 优先读取 JWT_SECRET_KEY，回退到 SECRET_KEY
    _jwt_env = os.getenv("JWT_SECRET_KEY") or os.getenv("SECRET_KEY")
    jwt_secret_key: str = _jwt_env if _jwt_env else "your-secret-key-change-in-production"

    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    max_file_size_mb: int = int(os.getenv("MAX_FILE_SIZE_MB", "15"))
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "1000"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "100"))

    # ── 数据库配置 ────────────────────────────────────────────────────
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///D:/learn-everything-main/test_database.db")

    # ── 环境标志 ─────────────────────────────────────────────────────
    ENV: str = os.getenv("ENV", "development")
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    model_config = SettingsConfigDict(extra="ignore", env_file=".env")

settings = Settings()
