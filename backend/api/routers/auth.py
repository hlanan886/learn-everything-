"""Authentication API routes (simplified single-user mode).

Handles current user info for the single-user scenario.
This is TASK-06 - API Routes layer, only calls services without business logic.
"""

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session


router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    responses={401: {"description": "Unauthorized"}},
)


@router.get("/me", response_model=dict)
async def read_current_me(token: str = Header(...)):
    """返回当前登录用户信息（单人模式：直接从 Token Header 解析默认用户）。

    Args:
        token: 从请求头 Authorization 或自定义 Header 中获取的 Token

    Returns:
        dict: 包含 user_id 的用户信息

    Notes:
        在单人模式下，不进行严格的 JWT 验证，直接返回默认用户。
        实际生产环境应实现完整的 OAuth2/JWT 认证流程。
    """
    try:
        # Simple validation: check if token is not empty
        if not token or len(token.strip()) == 0:
            raise HTTPException(status_code=401, detail="缺少认证凭证")

        # Single-user mode: return default user (no actual JWT verification)
        # In production, verify the JWT and extract user_id from payload
        return {"user_id": "default", "mode": "single_user"}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"认证失败: {str(e)}")


@router.post("/login", response_model=dict):
    """登录端点（单人模式简化版）。

    Returns:
        dict: 包含 access_token 和 user_id 的响应

    Notes:
        单人模式下无需密码验证，直接返回 token。
        实际生产环境应实现密码验证和 JWT 生成逻辑。
    """
    # TODO: Implement proper login with password verification in production
    return {
        "access_token": "dummy-jwt-token-for-single-user-mode",
        "token_type": "bearer",
        "user_id": "default"
    }
