"""记忆提取器 — 从对话/测验记录中提取结构化记忆。

触发时机（事件驱动，非 timer）：
    - 用户点击"完成费曼讨论"按钮
    - Quiz 全部答案提交后
    - 用户主动要求"总结一下"

每次只分析最近 2-3 轮对话，控制 token 消耗。
"""

from __future__ import annotations

import logging
from typing import Optional

from learning_ext.llm import chat_json
from learning_ext.memory.prompts import EXTRACTION_PROMPT
from learning_ext.memory.service import MemoryService

logger = logging.getLogger(__name__)


def extract_from_feynman_finish(
    svc: MemoryService,
    user_id: str,
    conversation_history: list[dict],
    node_title: str,
) -> int:
    """费曼讨论结束时提取记忆。

    Returns:
        新增的记忆条数
    """
    if not conversation_history:
        return 0

    # 只取最近 6 条消息（3 轮对话）
    recent = conversation_history[-6:] if len(conversation_history) > 6 else conversation_history
    text = "\n".join(f"{h['role']}: {h['content']}" for h in recent)

    memories = _extract_memories(svc, user_id, text, node_title=node_title)
    logger.info("[memory] 费曼结束提取: %d 条", len(memories))
    return len(memories)


def extract_from_quiz_completion(
    svc: MemoryService,
    user_id: str,
    quiz_results: list[dict],
) -> int:
    """Quiz 完成后提取记忆。

    Args:
        quiz_results: [{"question": "...", "correct": True/False, "feedback": "..."}]
    """
    if not quiz_results:
        return 0

    text_parts = []
    for r in quiz_results:
        status = "正确" if r.get("correct") else "错误"
        text_parts.append(f"[{status}] 题目: {r.get('question', '')}")
        if r.get("feedback"):
            text_parts.append(f"反馈: {r['feedback']}")

    text = "\n".join(text_parts)
    memories = _extract_memories(svc, user_id, text, quiz_summary=True)
    logger.info("[memory] Quiz 完成提取: %d 条", len(memories))
    return len(memories)


def extract_summary(
    svc: MemoryService,
    user_id: str,
    conversation_history: list[dict],
) -> int:
    """用户主动要求总结时提取记忆。"""
    if not conversation_history:
        return 0

    recent = conversation_history[-6:]
    text = "\n".join(f"{h['role']}: {h['content']}" for h in recent)
    memories = _extract_memories(svc, user_id, text, summary_only=True)
    logger.info("[memory] 手动总结提取: %d 条", len(memories))
    return len(memories)


def _extract_memories(
    svc: MemoryService,
    user_id: str,
    text: str,
    *,
    node_title: str = "",
    quiz_summary: bool = False,
    summary_only: bool = False,
) -> list[dict]:
    """调用 LLM 提取结构化记忆。"""
    parts = []
    if node_title:
        parts.append(f"当前学习节点：{node_title}")
    if quiz_summary:
        parts.append("场景：Quiz 测验结果汇总")
    if summary_only:
        parts.append("场景：用户要求总结对话")

    context = "\n".join(parts) if parts else "场景：对话分析"

    prompt = f"""{context}

【对话/记录内容】
{text}

{EXTRACTION_PROMPT}"""

    try:
        result = chat_json(prompt, temperature=0.1)
        if not isinstance(result, list):
            result = result.get("memories", []) if isinstance(result, dict) else []

        # 过滤低置信度
        valid = [m for m in result if m.get("content") and m.get("category")]
        if valid:
            svc.add(user_id, valid)

        return valid
    except Exception as e:
        logger.warning("[memory] 提取失败: %s", e, exc_info=True)
        return []
