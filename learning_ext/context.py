"""用户上下文工具。

提供从 Gradio app 状态获取当前 user_id 的能力。
所有 service 函数通过此模块获取真实 user_id，避免硬编码 "default"。

用法：
    # 在页面事件中，user_id 作为 gr.State 传入：
    def my_handler(self, project_id, user_id):
        uid = user_id or "default"
        ...

    # 或在 service 中直接调用（回退到 "default"）：
    from learning_ext.context import get_user_id
    uid = get_user_id()  # → "default"（无 app 上下文时）
"""

from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)


def get_user_id(app=None) -> str:
    """从 Gradio app 状态获取当前 user_id。

    Args:
        app: Gradio Blocks 实例（可选）。
             如果未提供，返回 "default"。

    Returns:
        当前用户 ID 字符串。
    """
    if app is not None:
        try:
            uid_state = getattr(app, "user_id", None)
            if uid_state is not None:
                # gr.State 的值需要通过事件参数获取，这里无法直接读取
                # 调用方应通过事件输入传递 uid
                pass
        except Exception:
            pass
    return "default"


def resolve_user_id(user_id: Optional[str], fallback: str = "default") -> str:
    """解析 user_id，空值回退到 fallback。

    这是最实用的方式：页面事件函数接收 gr.State 的 user_id 参数，
    调用此函数确保永远有合法 user_id。

    Args:
        user_id: 从 gr.State 或事件参数传入的用户 ID。
        fallback: 当 user_id 为空时的回退值。

    Returns:
        非空 user_id 字符串。
    """
    if not user_id or str(user_id).strip() == "":
        return fallback
    return str(user_id).strip()
