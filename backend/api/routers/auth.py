from __future__ import annotations

"""认证路由 - FastAPI."""

from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/api/auth", tags=["auth"])

class LoginRequest(BaseModel):
    username: str
    password: str

# TODO: 未来实现 JWT 认证，当前单用户模式下可简化

