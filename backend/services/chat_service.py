"""Chat 业务逻辑服务层。

从 StudyWorkbenchPage 和聊天相关功能抽取所有业务逻辑，适配 Session 参数，
返回纯 Python 对象/字典，不包含 Gradio 组件。所有函数接受 db: Session 作为第一个参数。
支持 Feynman/Socrates/MultiAgent/普通对话等多种对话模式，以及 SSE 流式响应。
"""

from __future__ import annotations

import logging
import time as _time
from typing import Any, Dict, List, Optional, Generator, Tuple, AsyncIterator

from sqlalchemy.orm import Session
from sqlmodel import select

from learning_ext.db.models import KnowledgeNode, LearningProject, NodeNote
from learning_ext.notes import get_note, save_note
from learning_ext.llm import chat
from learning_ext.feynman.service import feynman_chat, socrates_chat
from learning_ext.multiagent.orchestrator import multi_agent_chat
from learning_ext.memory.service import MemoryService
from learning_ext.memory.provider import SQLiteMemoryProvider
from learning_ext.memory.conversation import ConversationService

logger = logging.getLogger(__name__)


# ==================== A. 单 Agent 回复 ====================


def _single_agent_reply(
    db: Session,
    node: Optional[KnowledgeNode],
    proj: Optional[LearningProject],
    user_msg: str,
    mem_ctx: str = "",
    uid: str = "default",
) -> str:
    """单 Agent 答疑回复。

    Returns:
        AI 回复的文本字符串。
    """
    ctx = ""
    if node:
        ctx = (
            f"【学习主题】{proj.topic if proj else ''}\n"
            f"【当前知识点】{node.title} ({node.code})\n"
            f"【教学内容摘要】\n{(node.description or '')[:2000]}\n\n"
        )
    ctx += "【学习者最新消息】" + user_msg + "\n\n请基于当前知识点教学内容回答。如教学内容有误或需补充, 明确指出。Markdown, 500字内。"
    return chat(
        ctx,
        system="你是耐心的学习助教。基于学习者正在学习的知识点和教学内容, 解答疑问、纠正误解、补充知识。",
        temperature=0.4,
    )


# ==================== B. 多模式对话入口 ====================


def chat_send(
    db: Session,
    message: str,
    node_id: Optional[int],
    history: Optional[List[dict]],
    chat_mode: str = "chat",
    show_chain: bool = False,
    user_id: str = "default",
) -> Dict[str, Any]:
    """核心聊天回复入口函数，支持多种对话模式。

    Args:
        db: DB session
        message: 用户消息
        node_id: 知识点 ID（可为 None）
        history: 对话历史列表 [{role: 'user'|'assistant', content: str}, ...]
        chat_mode: 对话模式 ('chat', 'feynman', 'socrates', 'multiagent')
        show_chain: 是否显示思考过程（仅 multiagent 模式有效）
        user_id: 用户标识

    Returns:
        {
            "history": 更新后的对话历史,
            "mem_hint": 记忆激活提示,
            "reply": AI 回复内容,
            "error": 错误信息（如无则为空）,
            "feynman_finish_btn": 费曼模式结束按钮提示（仅 feynman 模式）,
        }
    """
    if not message or not message.strip():
        return {
            "history": history or [],
            "mem_hint": "",
            "reply": "",
            "error": "请输入消息内容",
            "feynman_finish_btn": None,
        }

    user_msg = message.strip()
    new_history = (history or []) + [{"role": "user", "content": user_msg}]

    mem_hint = ""
    reply = ""
    error = ""
    feynman_finish_btn = None

    try:
        node = db.get(KnowledgeNode, int(node_id)) if node_id else None
        proj = db.get(LearningProject, node.project_id) if node else None

        if chat_mode == "multiagent" and node is not None:
            # 多 Agent 协作模式
            result = multi_agent_chat(
                user_msg, node, proj.topic if proj else "",
            )
            chain = result.get("chain", [])
            final_reply = result.get("final", "")

            if chain and show_chain:
                chain_md = "### 🤖 Agent 思考过程\n"
                for step in chain:
                    role_icon = {
                        "planner": "📋", "teacher": "📚",
                        "critic": "🔍", "tutor": "💬",
                    }.get(step["role"], "🤖")
                    output_preview = (step["output"] or "")[:300]
                    chain_md += f"\n---\n#### {role_icon} **{step['role']}**\n\n{output_preview}"
                reply = chain_md + f"\n\n---\n\n{final_reply}"
            else:
                reply = final_reply

        elif chat_mode == "feynman" and node is not None:
            # 费曼模式：AI 扮小白，引导用户讲解
            reply = feynman_chat(
                node_title=node.title,
                node_description=(node.description or "")[:500],
                user_message=user_msg,
                history=history or [],
            )
            feynman_finish_btn = "结束费曼总结"

        elif chat_mode == "socrates" and node is not None:
            # 苏格拉底模式：启发式提问，不给答案
            reply = socrates_chat(
                node_title=node.title,
                node_description=(node.description or "")[:500],
                user_message=user_msg,
                history=history or [],
            )
        else:
            # 普通答疑模式
            from learning_ext.memory.service import MemoryService
            from learning_ext.memory.provider import SQLiteMemoryProvider

            svc = MemoryService(SQLiteMemoryProvider(db))
            mem_ctx = svc.build_context_for_chat(
                user_id, node_title=node.title if node else "",
                node_description=(node.description or "")[:500] if node else "",
            )
            if mem_ctx:
                lines = [l for l in mem_ctx.split("\n") if l.startswith("- [")]
                if lines:
                    mem_hint = f"🧠 已加载 {len(lines)} 条学习记忆"
            reply = _single_agent_reply(db, node, proj, user_msg, mem_ctx, uid=user_id)

        final_history = new_history + [{"role": "assistant", "content": reply}]

        return {
            "history": final_history,
            "mem_hint": mem_hint,
            "reply": reply,
            "error": "",
            "feynman_finish_btn": feynman_finish_btn,
        }

    except Exception as e:
        logger.exception("Chat service 失败")
        error = str(e)
        return {
            "history": new_history,
            "mem_hint": mem_hint,
            "reply": f"❌ 出错了: {e}",
            "error": error,
            "feynman_finish_btn": None,
        }


# ==================== C. 对话持久化 ====================


def persist_chat(
    node_id: Optional[int],
    user_msg: str,
    reply: str,
    user_id: str = "default",
    mode: str = "chat",
    db: Optional[Session] = None,
) -> None:
    """后台线程持久化对话到 DB。

    非阻塞调用，启动后台线程后立即返回。
    """
    nid = int(node_id) if node_id else None

    def _worker():
        try:
            from ktem.db.engine import engine as _engine
            from learning_ext.memory.conversation import ConversationService

            svc = ConversationService(_engine)
            pid = None
            if db is not None:
                try:
                    proj = db.exec(
                        select(LearningProject).order_by(
                            LearningProject.id.desc()
                        ).limit(1)
                    ).first()
                    if proj:
                        pid = proj.id
                except Exception:
                    pass

            sid = None
            try:
                sessions = svc.list_sessions(user_id, project_id=pid, mode=mode)
                if sessions:
                    sid = sessions[0].id
            except Exception:
                pass

            if sid is None and pid is not None:
                try:
                    sess = svc.create_session(
                        user_id, mode, pid, nid,
                        title=f"节点 #{nid}" if nid else "",
                    )
                    sid = sess.id
                except Exception:
                    pass

            if sid is not None:
                svc.async_add_message(sid, "user", user_msg)
                svc.async_add_message(sid, "assistant", reply)
        except Exception:
            logger.warning("[memory] 对话持久化失败", exc_info=True)

    # TODO: 实际实现中应使用 threading.Thread 启动后台线程
    # threading.Thread(target=_worker, daemon=True, name=f"le-persist-{nid or 'unknown'}").start()


# ==================== D. 记忆提取 ====================


def extract_memories_bg(
    node_id: Optional[int],
    user_msg: str,
    reply: str,
    history: Optional[List[dict]],
    user_id: str = "default",
) -> None:
    """后台线程分析对话，提取记忆。

    延迟 30s 执行，避免和持久化竞争。
    """
    nid = int(node_id) if node_id else None

    def _worker():
        time.sleep(30)
        try:
            from learning_ext.memory.service import MemoryService
            from learning_ext.memory.provider import SQLiteMemoryProvider

            svc = MemoryService(SQLiteMemoryProvider(db))
            recent = (history or [])[-6:] + [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": reply},
            ]
            query = f"{user_msg} {reply}"
            mems = svc.search(user_id, query, limit=3)
        except Exception:
            logger.warning("[memory] 对话记忆提取失败", exc_info=True)

    # TODO: 实际实现中应使用 threading.Thread 启动后台线程
    # threading.Thread(target=_worker, daemon=True, name=f"le-extract-{nid or 'unknown'}").start()


# ==================== E. 费曼模式结束总结 ====================


def feynman_finish(
    db: Session,
    node_id: Optional[int],
    project_id: int,
    history: List[dict],
    user_id: str = "default",
) -> str:
    """费曼对话结束，从对话历史中提取记忆并生成总结。

    Returns:
        诊断结果文本。
    """
    if not history:
        return "⚠️ 还没有对话记录"

    try:
        from learning_ext.memory.extractor import extract_from_feynman_finish
        from learning_ext.memory.service import MemoryService
        from learning_ext.memory.provider import SQLiteMemoryProvider

        svc = MemoryService(SQLiteMemoryProvider(db))
        count = extract_from_feynman_finish(
            svc, user_id, history,
            node_title=f"节点 #{node_id}" if node_id else "",
        )
        return f"✅ 已分析对话并提取 {count} 条学习记忆，下次出题/复习会更有针对性。"
    except Exception as e:
        logger.exception("费曼总结失败")
        return f"❌ 总结失败: {str(e)}"


# ==================== F. 对话历史并入正文 ====================


def append_last_assistant_to_node(
    db: Session,
    node_id: int,
    history: List[dict],
    user_id: str = "default",
) -> Tuple[str, str]:
    """将最后一条 AI 助手回复并入到知识点正文中。

    Args:
        db: DB session
        node_id: 知识点 ID
        history: 对话历史
        user_id: 用户 ID

    Returns:
        (updated_content, status_message) — 更新后的正文内容和状态提示。
    """
    if not node_id:
        return "", "⚠️ 请先选择知识点"

    user_question = ""
    assistant_reply = ""
    for item in reversed(history or []):
        role = item.get("role")
        content = (item.get("content") or "").strip()
        if role == "assistant" and content and not assistant_reply:
            assistant_reply = content
            continue
        if role == "user" and content and assistant_reply:
            user_question = content
            break

    if not assistant_reply:
        return "", "⚠️ 还没有可并入正文的 AI 助教回答"

    supplement = build_ai_supplement_markdown(user_question, assistant_reply)

    try:
        node = db.get(KnowledgeNode, node_id)
        if not node:
            return "", "⚠️ 知识点不存在"

        current = (node.description or "").rstrip()
        node.description = f"{current}\n\n{supplement}" if current else supplement
        db.add(node)
        db.commit()
        updated = node.description

        return updated, "✅ 已并入本节正文末尾，原内容未改动"
    except Exception as e:
        return "", f"❌ 并入失败: {str(e)}"


# ==================== G. 辅助函数 ====================


def build_ai_supplement_markdown(user_question: str, assistant_reply: str) -> str:
    """构建 AI 补充内容的 Markdown 格式。"""
    lines = [
        "---",
        "",
        "## AI 助教补充",
    ]
    if user_question:
        lines.append(f"> 学习者追问：{user_question}")
    lines.extend([assistant_reply.strip()])
    return "\n".join(lines)
