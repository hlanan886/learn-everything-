"""依赖注入模块 - FastAPI 的 DB session + 单用户上下文.

从 learning_ext.db.engine 统一获取数据库引擎，保持一致性。
"""

import os
from typing import Generator, Optional
from sqlalchemy.orm import Session, sessionmaker
from fastapi import Depends, HTTPException, Security
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

# ── 统一数据库引擎（来源: learning_ext.db.engine，读根 .env 的 DATABASE_URL）──
from learning_ext.db.engine import engine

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
