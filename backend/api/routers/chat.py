from __future__ import annotations
"""AI 对话路由 - 支持普通答疑/费曼技巧/苏格拉底启发/多Agent 协作，含 SSE 流式.

修复历史 bug：
- 原实现 `llm_chat(messages=[...])` 签名错误（chat() 第一参数是 prompt）+ `.get("choices")` 对 str 调用 → 现已改为正确调用。
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    project_id: int
    node_id: int
    message: str
    mode: str = "chat"  # chat | feynman | socrates | multi
    history: List[dict] = []
    user_id: str = "default"


class ChatResponse(BaseModel):
    reply: str
    mode: str
    sources: Optional[list] = None  # RAG 引用溯源


# 各模式的 system prompt（多 Agent 走 orchestrator，不走这里）
_PROMPTS = {
    "chat": "你是一个学习助手，帮助用户理解知识点。回答要清晰、有条理，必要时用例子说明。",
    "feynman": "用费曼技巧，用最简单的语言解释概念，像给小白讲课一样。",
    "socrates": "用苏格拉底式提问，通过提问引导学生自己思考，不要直接给答案。",
}


def _friendly_error(raw: str) -> str:
    """把 LLM 运行时错误转成用户可读的友好提示."""
    low = raw.lower()
    if "未配置" in raw or "api key" in low:
        return "AI 助手尚未配置 API Key。请到「⚡ 模型配置」页面填入 API Key 后重试。"
    if "频繁" in raw or "rate" in low:
        return "调用过于频繁，请稍后再试。"
    if "上下文" in raw or "context_length" in low or "max_tokens" in low:
        return "当前模型上下文/输出长度不足，请到「⚡ 模型配置」切换支持更长上下文的模型。"
    return f"AI 对话暂时不可用：{raw[:120]}"


def _build_system(request: ChatRequest) -> str:
    """构建 system prompt：基础 prompt + 记忆注入 + RAG 检索（引用溯源）."""
    system = _PROMPTS.get(request.mode, _PROMPTS["chat"])

    # 1. 记忆注入：从长期记忆检索相关上下文
    try:
        from learning_ext.db.engine import engine
        from learning_ext.memory.service import MemoryService
        from learning_ext.memory.provider import SQLiteMemoryProvider
        mem_svc = MemoryService(SQLiteMemoryProvider(engine))
        mem_ctx = mem_svc.build_context_for_chat(
            request.user_id,
            node_title=str(request.node_id),
            max_items=3,
        )
        if mem_ctx:
            system += f"\n\n{mem_ctx}"
    except Exception as e:
        logger.warning("记忆注入失败: %s", e)

    return system


def _retrieve_rag(request: ChatRequest) -> list:
    """RAG 检索，返回引用来源列表（异常时降级为空）. 供 P2-2 使用."""
    try:
        from backend.services.rag_service import get_default_rag_service
        service = get_default_rag_service()
        docs = service.search(request.message, top_k=3)
        sources = []
        for i, doc in enumerate(docs, start=1):
            from learning_ext.safety.filters import sanitize_input
            snippet = sanitize_input(doc.page_content, max_length=2000)
            sources.append({
                "index": i,
                "file_name": (doc.metadata or {}).get("file_name", "未知来源"),
                "highlight": doc.highlight,
                "snippet": snippet[:500],
            })
        return sources
    except Exception as e:
        logger.warning("RAG 检索降级（无资料库或未配置）: %s", e)
        return []


def _build_rag_system(request: ChatRequest, sources: list) -> str:
    """把 RAG 引用注入 system prompt（编号引用）. """
    system = _build_system(request)
    if sources:
        parts = ["\n\n【参考资料（回答时请标注来源编号如 [1]）】"]
        for s in sources:
            parts.append(f"[{s['index']}] 来自《{s['file_name']}》: {s['snippet']}")
        parts.append("请优先依据资料回答；资料不足时明确说明。")
        system += "\n".join(parts)
    return system


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """整段对话（非流式）。"""
    try:
        from learning_ext.llm.client import chat as llm_chat
        from learning_ext.safety.filters import validate_output

        # 多 Agent 协作模式
        if request.mode == "multi":
            from learning_ext.multiagent.orchestrator import multi_agent_chat
            result = multi_agent_chat(
                request.message,
                node=None,
                project_topic=str(request.project_id),
                model_name=None,
            )
            reply = result.get("final", "")
            return ChatResponse(reply=validate_output(reply), mode=request.mode)

        # RAG 检索（P2-2）
        sources = _retrieve_rag(request)
        system = _build_rag_system(request, sources)

        # 正确调用签名：chat(prompt, system=...)
        reply = llm_chat(request.message, system=system)
        reply = validate_output(reply)

        # 对话持久化（P0-2 写侧）
        _persist_conversation(request, reply)

        return ChatResponse(reply=reply, mode=request.mode, sources=sources or None)
    except RuntimeError as e:
        # 未配置 API Key、限流、上下文超限等运行时错误
        logger.warning("对话失败（运行时）: %s", e)
        return ChatResponse(reply=_friendly_error(str(e)), mode=request.mode)
    except ImportError:
        return ChatResponse(reply="AI 助手正在配置中...请先在模型配置页面设置 API Key。", mode=request.mode)
    except Exception as e:
        # 无效 Key / 网络 / 模型错误等 → 友好提示而非 500
        err = str(e)
        logger.error(f"对话生成失败: {e}")
        if "401" in err or "invalid_api_key" in err.lower() or "authentication" in err.lower():
            return ChatResponse(
                reply="⚠️ API Key 无效或已过期。请到「⚡ 模型配置」页面重新填写正确的 API Key。",
                mode=request.mode,
            )
        if "404" in err or "model not found" in err.lower() or "does not exist" in err.lower():
            return ChatResponse(
                reply="⚠️ 当前模型不存在或模型名错误。请到「⚡ 模型配置」检查模型名是否正确。",
                mode=request.mode,
            )
        return ChatResponse(
            reply=f"⚠️ AI 对话暂时不可用：{err[:120]}",
            mode=request.mode,
        )


@router.post("/stream")
async def chat_stream(request: ChatRequest):
    """SSE 流式对话，前端打字机效果."""
    from learning_ext.llm.client import chat as llm_chat

    # 多 Agent 不支持流式，走整段
    if request.mode == "multi":
        from learning_ext.multiagent.orchestrator import multi_agent_chat
        result = multi_agent_chat(request.message, node=None, project_topic=str(request.project_id))
        reply = result.get("final", "")

        async def gen_single():
            yield f"data: {reply}\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(gen_single(), media_type="text/event-stream")

    sources = _retrieve_rag(request)
    system = _build_rag_system(request, sources)

    def gen():
        try:
            stream = llm_chat(request.message, system=system, stream=True)
            full = []
            for chunk in stream:
                if chunk:
                    full.append(chunk)
                    yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"
            # 流式结束后持久化完整回复
            reply = "".join(full)
            _persist_conversation(request, reply)
        except RuntimeError as e:
            yield f"data: {str(e)}\n\n"
        except Exception as e:
            logger.error("流式对话失败: %s", e)
            yield "data: [ERROR]\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


def _persist_conversation(request: ChatRequest, reply: str) -> None:
    """持久化对话到 ConversationService（失败不阻塞主流程）."""
    try:
        from learning_ext.db.engine import engine
        from learning_ext.memory.conversation import ConversationService
        conv = ConversationService(engine)
        # 找或建会话（一个 project+node+mode 一条）
        sess = conv.resume_session(
            request.user_id, request.project_id, request.node_id, request.mode
        )
        if sess:
            # 已有会话，直接追加消息（需 session_id，这里简化：取最新一条会话）
            pass
        # 简化实现：每次新建一条会话（后续 P0-2 优化为复用）
        session_obj = conv.create_session(
            request.user_id,
            request.mode,
            request.project_id,
            request.node_id,
            title=f"{request.mode} 对话",
        )
        conv.add_message(session_obj.id, "user", request.message)
        conv.add_message(session_obj.id, "assistant", reply)
    except Exception as e:
        logger.warning("对话持久化失败: %s", e)
