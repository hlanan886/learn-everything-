"""统一数据库引擎来源。

所有业务模块（memory、quiz、progress、FastAPI deps）都从这里拿 engine，
避免各模块各自 create_engine 导致多库/相对路径不一致。

数据库地址来源：
    1. backend.config.settings.database_url（根 .env 的 DATABASE_URL）
    2. 环境变量 DATABASE_URL
    3. 默认 sqlite:///./test_database.db
"""

from __future__ import annotations

import logging
import os

from sqlalchemy import create_engine
from sqlmodel import SQLModel

logger = logging.getLogger(__name__)

# 优先读 backend.config（根 .env），回退到环境变量/默认
try:
    from backend.config import settings
    DATABASE_URL = settings.database_url or os.getenv("DATABASE_URL", "sqlite:///./test_database.db")
except Exception:
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./test_database.db")

# SQLite 需要 check_same_thread=False 以支持多线程（FastAPI + 后台生成线程）
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

logger.info("[db] 统一数据库引擎: %s", DATABASE_URL)


def ensure_tables() -> None:
    """幂等创建所有已注册的 SQLModel 表."""
    # 导入模型以触发 SQLModel.metadata 注册
    import learning_ext.db.models  # noqa: F401
    # 记忆/会话表定义在 memory 子模块，需显式导入才能建表
    import learning_ext.memory.provider  # noqa: F401  (Memory → le_memory)
    import learning_ext.memory.conversation  # noqa: F401  (会话/消息表)
    SQLModel.metadata.create_all(engine)
    logger.info("[db] 数据库表已就绪")
