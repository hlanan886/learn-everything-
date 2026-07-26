"""记忆提取 / 注入的 Prompt 模板。"""

from __future__ import annotations

# ---- 提取 Prompt ----

EXTRACTION_PROMPT = """从以下对话/记录中提取学习者特征，返回 JSON 数组：

[
  {
    "category": "profile|error_pattern|preference|conversation_state",
    "content": "记忆内容（简洁陈述句）",
    "confidence": 0.0-1.0,
    "source": "extractor|inferred"
  }
]

类别说明:
- profile: 用户背景、技能水平、学习经历
- error_pattern: 反复出现的错误类型、理解盲区
- preference: 学习风格偏好、表达方式偏好
- conversation_state: 对话中断点、正在进行的学习活动

置信度规则:
- 用户亲口说的 → 1.0
- 直接推断（连续 3 次同类错误）→ 0.8
- 推测性的 → 0.5
- 纯猜测 → 不要返回

只返回 JSON 数组，不要额外说明。"""


# ---- 注入 Prompt（供 Dashboard 渲染用） ----

MEMORY_RENDER_TEMPLATE = """🧠 **我的学习画像**

{memories_md}

*最后更新: {last_updated}*"""


# ---- 费曼结束提取 Prompt ----

FEYNMAN_FINISH_EXTRACT = """你是一位学习分析师。根据以下费曼讨论记录，提取学习者的关键特征。

【讨论节点】{node_title}
【对话记录】
{conversation}

请提取：
1. 用户展示的知识水平（profile）
2. 用户暴露的理解漏洞（error_pattern）
3. 用户的学习风格偏好（preference）
4. 当前讨论的进展状态（conversation_state）

返回 JSON 数组，格式同上。"""
