"""可观测性指标收集器。

轻量级内存指标 + SQLite 持久化，用于 dashboard 健康面板展示。
"""

from __future__ import annotations

import logging
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)


class MetricsCollector:
    """轻量指标收集器，内存 dict 存储。"""

    def __init__(self):
        # LLM 调用指标
        self._llm_calls: list[dict] = []
        # 内容生成指标
        self._generations: list[dict] = []
        # 今日统计
        self._today_stats: dict[str, int] = defaultdict(int)
        self._today_date: str = ""

    def _ensure_today(self):
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if self._today_date != today:
            self._today_stats.clear()
            self._today_date = today

    def record_llm_call(
        self,
        duration_sec: float,
        success: bool,
        tokens_out: int = 0,
        error: str = "",
    ):
        """记录一次 LLM 调用。"""
        self._ensure_today()
        entry = {
            "time": time.time(),
            "duration": duration_sec,
            "success": success,
            "tokens_out": tokens_out,
            "error": error[:200],
        }
        self._llm_calls.append(entry)
        self._today_stats["total_llm_calls"] += 1
        if not success:
            self._today_stats["errors"] += 1
        # 保持最近 500 条
        if len(self._llm_calls) > 500:
            self._llm_calls = self._llm_calls[-500:]

    def record_content_generation(
        self, node_id: int, duration_sec: float, success: bool, word_count: int = 0
    ):
        """记录内容生成。"""
        self._ensure_today()
        entry = {
            "time": time.time(),
            "node_id": node_id,
            "duration": duration_sec,
            "success": success,
            "word_count": word_count,
        }
        self._generations.append(entry)
        self._today_stats["content_generations"] += 1
        if not success:
            self._today_stats["gen_errors"] += 1

    def get_health_status(self) -> dict:
        """获取系统健康状态汇总。"""
        self._ensure_today()
        calls = self._llm_calls
        total = len(calls)
        successes = sum(1 for c in calls if c["success"])
        errors = total - successes

        avg_duration = 0.0
        max_duration = 0.0
        if calls:
            durations = [c["duration"] for c in calls]
            avg_duration = sum(durations) / len(durations)
            max_duration = max(durations)

        return {
            "today_total_calls": self._today_stats.get("total_llm_calls", 0),
            "today_errors": self._today_stats.get("errors", 0),
            "today_generations": self._today_stats.get("content_generations", 0),
            "avg_duration_sec": round(avg_duration, 2),
            "max_duration_sec": round(max_duration, 2),
            "error_rate": f"{errors/total*100:.1f}%" if total > 0 else "N/A",
            "recent_calls": len(calls),
        }
