"""LLM 配置路由 — 接收前端 quick-setup 传入的 API Key / 模型 / base_url.

前端保存配置时调用 POST /api/config/llm，把配置写入 config_store，
并让 llm.client 的配置缓存失效，使新配置立即生效。
"""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel

from learning_ext import config_store
from learning_ext.llm import client as llm_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/config", tags=["config"])


class LlmConfigRequest(BaseModel):
    """前端传入的 LLM 配置. 空串/None 表示保持或清除对应项."""
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    chat_model: Optional[str] = None
    embed_model: Optional[str] = None


@router.post("/llm")
async def save_llm_config(cfg: LlmConfigRequest):
    """保存 LLM 配置并让缓存失效，使新配置立即生效."""
    updates = cfg.model_dump(exclude_none=True)
    result = config_store.set_config(updates)
    # 清空 llm.client 的配置缓存，下次调用即读取新配置
    llm_client.invalidate_cache()
    logger.info(
        "[config] 已更新 LLM 配置: base_url=%s chat_model=%s embed_model=%s (key %s)",
        result.get("base_url") or "(保留)",
        result.get("chat_model") or "(保留)",
        result.get("embed_model") or "(保留)",
        "已设置" if result.get("api_key") else "(未设置)",
    )
    return {
        "success": True,
        "configured": bool(result.get("api_key")),
        "message": "LLM 配置已保存并生效",
    }


@router.get("/llm/status")
async def get_llm_config_status():
    """查询当前配置状态（脱敏，不返回完整 key）."""
    cfg = config_store.get_config()
    return {
        "configured": bool(cfg.get("api_key")),
        "base_url": cfg.get("base_url") or None,
        "chat_model": cfg.get("chat_model") or None,
        "embed_model": cfg.get("embed_model") or None,
        "key_masked": (cfg.get("api_key")[:4] + "****") if cfg.get("api_key") else None,
    }


@router.post("/llm/clear")
async def clear_llm_config():
    """清除 LLM 配置（前端点"清除 Key"时调用）."""
    config_store.invalidate()
    llm_client.invalidate_cache()
    return {"success": True, "configured": False, "message": "LLM 配置已清除"}
