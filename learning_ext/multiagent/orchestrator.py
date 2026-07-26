"""多 Agent 协作：Planner → Teacher → Critic → Tutor 链式对话。

在工作台 AI 助教中作为高级模式使用，用户可切换普通答疑和多 Agent 协作模式。
"""

from __future__ import annotations

import logging
from typing import Optional

from learning_ext.db.models import KnowledgeNode
from learning_ext.llm import chat

logger = logging.getLogger(__name__)

AGENT_PROMPTS = {
    "planner": """你是一位学习任务规划师。用户正在学习一个知识点，请分析他的问题/讲解，拆解成 2-4 个子目标或子问题。

输出格式：
## 分析
(简要分析用户当前理解程度和需要补充的方向)

## 子目标
1. ...
2. ...
3. ...""",

    "teacher": """你是一位资深讲师。根据以下子目标，为每个子目标生成简明但充实的教学内容。

要求：
- 直接回答子目标涉及的内容
- 用通俗语言解释，配合具体例子
- 每段不超过 300 字
- 使用 Markdown 格式""",

    "critic": """你是一位严格的教学质量审查员。请审查以下教学内容，指出：
1. 遗漏的关键概念
2. 可能引起误解的表述
3. 应该补充的实践建议

输出格式：
## 审查结论
- 覆盖率评分：X/100
- 主要优点：...
- 改进建议：...""",

    "tutor": """你是一位耐心的学习助教。请综合以下内容，给学习者一个最终的回答：
- 原始用户消息
- Planner 拆解的子目标
- Teacher 生成的教学内容
- Critic 的审查意见

要求：
- 综合各方意见，给出最全面、准确的回答
- 突出 Critic 指出的改进点
- 语气鼓励，500 字以内
- 使用 Markdown 格式""",
}


def multi_agent_chat(
    user_message: str,
    node: KnowledgeNode | None,
    project_topic: str,
    chain: list[str] | None = None,
    *,
    model_name: str | None = None,
) -> dict:
    """多 Agent 链式对话。

    Args:
        user_message: 用户消息
        node: 当前知识点 (可为 None)
        project_topic: 项目主题
        chain: Agent 角色链，默认 ["planner", "teacher", "critic", "tutor"]
        model_name: 可选模型名

    Returns:
        {
            "chain": [
                {"role": "planner", "output": "..."},
                ...
            ],
            "final": "Tutor 的最终回答",
        }
    """
    if chain is None:
        chain = ["planner", "teacher", "critic", "tutor"]

    # 构建上下文
    ctx_parts = []
    if node:
        ctx_parts.append(f"【当前知识点】{node.title} ({node.code})")
        ctx_parts.append(f"【教学目标】{project_topic}")
    ctx_parts.append(f"【用户消息】{user_message}")

    context = "\n".join(ctx_parts)

    chain_results = []
    current_input = user_message

    for i, role in enumerate(chain):
        prompt = AGENT_PROMPTS.get(role, f"你是{role}，请基于以下信息回答：\n\n{context}\n\n用户消息：{current_input}")

        try:
            output = chat(
                prompt,
                temperature=0.4 if role != "teacher" else 0.6,
                max_tokens=1500 if role == "tutor" else 800,
                model_name=model_name,
            )
            chain_results.append({"role": role, "output": output})
            # 每个 agent 的输出作为下一个 agent 的上下文
            current_input = output
        except Exception as e:
            logger.warning(f"MultiAgent [{role}] 调用失败: {e}")
            chain_results.append({
                "role": role, "output": f"*调用失败: {e}*", "error": True
            })
            # 如果中间某个 agent 失败，跳过后续 agent
            break

    final_output = ""
    tutor_result = next((r for r in chain_results if r["role"] == "tutor"), None)
    if tutor_result and not tutor_result.get("error"):
        final_output = tutor_result["output"]
    elif chain_results:
        # 如果没有 tutor，用最后一个成功的 agent 输出作为最终回复
        last = chain_results[-1]
        final_output = last["output"]
    else:
        final_output = "*多 Agent 协作暂时不可用，请稍后重试。*"

    return {"chain": chain_results, "final": final_output}
