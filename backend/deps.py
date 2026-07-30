"""依赖注入模块 - FastAPI 的 DB session + 单用户上下文.

从 config.py 读取数据库配置，保持一致性。
"""

import os
from typing import Generator, Optional
from sqlalchemy.orm import Session, sessionmaker
from fastapi import Depends, HTTPException, Security
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import create_engine

# ── 数据库引擎配置 ───────────────────────────────────────────────────
# 优先使用 config.py 中的 Settings.database_url，回退到环境变量或默认值
try:
    from backend.config import settings
    database_url = settings.database_url
except Exception:
    # 如果无法导入 config（如 init_db.py 运行时），使用环境变量回退
    database_url = os.getenv("DATABASE_URL", "sqlite:///./test_database.db")

engine = create_engine(database_url, connect_args={"check_same_thread": False})
LocalSession = sessionmaker(bind=engine)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def get_db() -> Generator[Session, None, None]:
    """数据库会话依赖."""
    db = LocalSession()
    try:
        yield db
    finally:
        db.close()

def get_current_user(token: str = Depends(oauth2_scheme)) -> str:
    """单用户模式：返回固定用户ID（生产环境替换为JWT验证）."""
    # 单用户模式下，忽略token，返回固定值
    return "single_user_default"

# 对外公开 engine，供 init_db.py 等工具使用
__all__ = ["engine", "get_db", "get_current_user"]
