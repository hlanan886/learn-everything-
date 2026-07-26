"""安全护栏：输入过滤、输出验证、速率限制。"""

from __future__ import annotations

import time
from collections import defaultdict


def sanitize_input(text: str, max_length: int = 8000) -> str:
    """清理用户输入: 截断超长文本、移除 null 字节等危险字符。

    Returns:
        清理后的文本
    """
    if not text:
        return ""
    # 移除 null 字节 (注入常见载体)
    text = text.replace("\x00", "")
    # 截断超长输入
    if len(text) > max_length:
        text = text[:max_length] + "\n\n... (输入过长已截断)"
    return text


def validate_output(text: str, min_length: int = 5) -> str:
    """验证 LLM 输出: 确保非空、合理长度。

    Returns:
        验证后的文本，如果异常则返回降级提示
    """
    if not text:
        return "*模型返回了空内容，请稍后重试*"
    stripped = text.strip()
    if len(stripped) < min_length:
        return f"*模型返回内容过短 ({len(stripped)} 字符)，可能生成不完整*"
    return text


class RateLimiter:
    """滑动窗口限流器。

    Args:
        max_requests: 窗口内最大请求数
        window_seconds: 时间窗口(秒)
    """

    def __init__(self, max_requests: int = 30, window_seconds: float = 60.0):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, list[float]] = defaultdict(list)

    def allow(self, key: str = "default") -> bool:
        """检查是否允许调用。True=允许。"""
        now = time.time()
        window_start = now - self.window_seconds

        # 清理过期记录
        timestamps = self._requests[key]
        self._requests[key] = [t for t in timestamps if t > window_start]

        if len(self._requests[key]) >= self.max_requests:
            return False

        self._requests[key].append(now)
        return True

    def get_remaining(self, key: str = "default") -> int:
        """返回当前窗口内剩余可用次数。"""
        now = time.time()
        window_start = now - self.window_seconds
        timestamps = [t for t in self._requests.get(key, []) if t > window_start]
        return max(0, self.max_requests - len(timestamps))
