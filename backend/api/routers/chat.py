from __future__ import annotations
"""AI 对话路由 - 支持普通答疑/费曼技巧/苏格拉底启发三种模式."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
import logging
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["chat"])
class ChatRequest(BaseModel):
    project_id: int; node_id: int; message: str; mode: str = "chat"; history: List[dict] = []
class ChatResponse(BaseModel):
    reply: str; mode: str
@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        from learning_ext.llm.client import chat as llm_chat
        prompts = {"chat": "你是一个学习助手，帮助用户理解知识点。", "feynman": "用费曼技巧，用最简单的语言解释。", "socrates": "用苏格拉底式提问，通过提问引导学生。"}
        system = prompts.get(request.mode, prompts["chat"])
        response = llm_chat(messages=[{"role": "system", "content": system}, {"role": "user", "content": request.message}])
        reply = response.get("choices", [{}])[0].get("message", {}).get("content", "") or "抱歉，我暂时无法回答。"
        return ChatResponse(reply=reply, mode=request.mode)
    except ImportError:
        return ChatResponse(reply="AI 助手正在配置中...请先在模型配置页面设置 API Key。", mode=request.mode)
    except Exception as e:
        logger.error(f"对话生成失败: {e}")
        raise HTTPException(status_code=500, detail="对话生成失败")