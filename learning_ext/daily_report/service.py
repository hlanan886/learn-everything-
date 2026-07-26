"""日报生成服务 + 定时调度器。

聚合当日学习数据 → LLM 生成 markdown 日报 → 落库 DailyReport。

定时调度器使用 threading.Timer 实现轻量级后台调度，无需额外依赖。
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlmodel import Session, col, func, select

from learning_ext.db.models import (
    DailyReport,
    KnowledgeNode,
    ProgressRecord,
    QuizAttempt,
    QuizQuestion,
    ReviewLog,
)
from learning_ext.llm import chat

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是一位学习分析助手。根据用户今天的学习数据，生成一份简洁、有洞察力的学习日报。

日报格式：
# 📅 学习日报 [日期]

## 今日概览
- 学习时长：X 分钟
- 复习卡片：X 张
- 测验题目：X 题（正确率 X%）
- 知识点进展：X 个

## 详细记录
### 复习情况
...

### 测验表现
...

### 学习进度
...

## 明日建议
- ...

要求：
- 数据准确，基于提供的统计数据
- 建议具体可执行
- 语气鼓励但不敷衍
- 总篇幅 300-500 字"""


def generate_daily_report(
    session: Session,
    user_id: str = "default",
    project_id: Optional[int] = None,
    report_date: Optional[datetime] = None,
    *,
    model_name: Optional[str] = None,
) -> DailyReport:
    """聚合今日学习数据，调用 LLM 生成日报，落库返回。

    Args:
        session: DB session
        user_id: 用户 ID
        project_id: 项目 ID (None=所有项目)
        report_date: 报告日期 (None=今天)
        model_name: 可选模型名
    """
    if report_date is None:
        report_date = datetime.now(timezone.utc)

    today_start = report_date.replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow = today_start + timedelta(days=1)

    # 1. 学习时长
    study_stmt = (
        select(func.sum(ProgressRecord.value))
        .where(col(ProgressRecord.user_id) == user_id)
        .where(col(ProgressRecord.metric) == "study_minutes")
        .where(col(ProgressRecord.recorded_at) >= today_start)
        .where(col(ProgressRecord.recorded_at) < tomorrow)
    )
    if project_id is not None:
        study_stmt = study_stmt.where(col(ProgressRecord.project_id) == project_id)
    study_minutes = float(session.exec(study_stmt).first() or 0)

    # 2. 复习卡片数
    review_stmt = (
        select(func.count(ReviewLog.id))
        .where(col(ReviewLog.user_id) == user_id)
        .where(col(ReviewLog.reviewed_at) >= today_start)
        .where(col(ReviewLog.reviewed_at) < tomorrow)
    )
    if project_id is not None:
        review_stmt = review_stmt.where(
            col(ReviewLog.card_id).in_(
                select(ReviewLog.card_id).where(
                    col(ReviewLog.user_id) == user_id
                )
            )
        )
    cards_reviewed = int(session.exec(review_stmt).first() or 0)

    # 3. 测验统计
    quiz_stmt = (
        select(QuizAttempt.is_correct)
        .join(QuizQuestion, QuizAttempt.question_id == QuizQuestion.id)
        .where(col(QuizAttempt.user_id) == user_id)
        .where(col(QuizAttempt.attempted_at) >= today_start)
        .where(col(QuizAttempt.attempted_at) < tomorrow)
    )
    if project_id is not None:
        quiz_stmt = quiz_stmt.where(
            col(QuizQuestion.node_id).in_(
                select(KnowledgeNode.id).where(
                    col(KnowledgeNode.project_id) == project_id
                )
            )
        )
    attempts = list(session.exec(quiz_stmt).all())
    total_questions = len(attempts)
    correct_count = sum(1 for a in attempts if a)
    quiz_accuracy = round(correct_count / total_questions * 100, 1) if total_questions > 0 else 0

    # 4. 节点状态变化
    node_change_stmt = (
        select(func.count(KnowledgeNode.id))
        .where(col(KnowledgeNode.updated_at) >= today_start)
        .where(col(KnowledgeNode.updated_at) < tomorrow)
    )
    if project_id is not None:
        node_change_stmt = node_change_stmt.where(
            col(KnowledgeNode.project_id) == project_id
        )
    nodes_changed = int(session.exec(node_change_stmt).first() or 0)

    # 5. 本周累计
    week_ago = report_date - timedelta(days=7)
    week_stmt = (
        select(func.sum(ProgressRecord.value))
        .where(col(ProgressRecord.user_id) == user_id)
        .where(col(ProgressRecord.metric) == "study_minutes")
        .where(col(ProgressRecord.recorded_at) >= week_ago)
    )
    if project_id is not None:
        week_stmt = week_stmt.where(col(ProgressRecord.project_id) == project_id)
    week_minutes = float(session.exec(week_stmt).first() or 0)

    # 构建 prompt
    date_str = report_date.strftime("%Y-%m-%d")
    prompt = f"""请为 {date_str} 生成学习日报。

【今日数据】
- 学习时长：{study_minutes:.0f} 分钟
- 复习卡片：{cards_reviewed} 张
- 测验题目：{total_questions} 题（正确率 {quiz_accuracy}%）
- 知识点状态变更：{nodes_changed} 个
- 近 7 天累计学习：{week_minutes:.0f} 分钟

{'【项目限定】' if project_id else ''}以下数据仅针对当前项目进行统计。

请基于以上数据生成日报。如果某项数据为空或为零，如实说明即可。"""

    # 调用 LLM
    try:
        content = chat(
            prompt,
            system=SYSTEM_PROMPT,
            model_name=model_name,
            temperature=0.5,
            max_tokens=1500,
        )
    except Exception as e:
        logger.warning(f"日报生成失败: {e}")
        content = f"### 今日学习日报 ({date_str})\n\n*日报生成失败：{e}*\n\n"
        content += f"- 学习时长：{study_minutes:.0f} 分钟\n"
        content += f"- 复习卡片：{cards_reviewed} 张\n"
        content += f"- 测验题目：{total_questions} 题\n"

    # 写入 DB
        report = DailyReport(
            user_id=user_id,
            project_id=project_id,
            report_date=today_start,
            content=content,
            study_minutes=int(study_minutes),
            cards_reviewed=cards_reviewed,
            nodes_progressed=nodes_changed,
        )
        session.add(report)
        session.commit()
        session.refresh(report)
        return report

    report = DailyReport(
        user_id=user_id,
        project_id=project_id,
        report_date=today_start,
        content=content,
        study_minutes=int(study_minutes),
        cards_reviewed=cards_reviewed,
        nodes_progressed=nodes_changed,
    )
    session.add(report)
    session.commit()
    session.refresh(report)
    return report


# ============================================================
# 定时调度器
# ============================================================

_scheduler_instance: Optional["_DailyReportScheduler"] = None


class _DailyReportScheduler:
    """轻量级日报定时调度器。

    使用 threading.Timer 实现，无需安装 schedule 等第三方库。
    支持配置每日生成时间，手动触发覆盖自动触发。
    """

    def __init__(
        self,
        hour: int = 22,
        minute: int = 0,
        user_id: str = "default",
        project_id: Optional[int] = None,
    ):
        """初始化调度器。

        Args:
            hour: 每日生成日报的小时（24h制），默认 22:00
            minute: 每日生成日报的分钟，默认 0
            user_id: 用户 ID
            project_id: 项目 ID (None=所有项目)
        """
        self.hour = hour
        self.minute = minute
        self.user_id = user_id
        self.project_id = project_id
        self._timer: Optional[threading.Timer] = None
        self._running = False
        self._last_auto_run: Optional[datetime] = None

    def start(self):
        """启动调度器，安排第一次定时任务。"""
        if self._running:
            logger.info("[scheduler] 调度器已在运行")
            return
        self._running = True
        self._schedule_next()
        logger.info(
            f"[scheduler] 已启动，每天 {self.hour:02d}:{self.minute:02d} 自动生成日报"
        )

    def stop(self):
        """停止调度器。"""
        self._running = False
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
        logger.info("[scheduler] 已停止")

    def _schedule_next(self):
        """计算到下一次触发时间的延迟，安排 Timer。"""
        now = datetime.now()
        target = now.replace(hour=self.hour, minute=self.minute, second=0, microsecond=0)

        # 如果今天的时间已过，安排到明天
        if target <= now:
            target += timedelta(days=1)

        delay_secs = (target - now).total_seconds()
        logger.info(f"[scheduler] 下次触发: {target.strftime('%Y-%m-%d %H:%M:%S')} "
                     f"(延迟 {delay_secs:.0f}s)")
        self._timer = threading.Timer(delay_secs, self._trigger)
        self._timer.daemon = True
        self._timer.start()

    def _trigger(self):
        """触发日报生成。"""
        if not self._running:
            return

        try:
            from ktem.db.engine import engine as db_engine

            with Session(db_engine) as session:
                report = generate_daily_report(
                    session,
                    user_id=self.user_id,
                    project_id=self.project_id,
                )
                logger.info(
                    f"[scheduler] 日报已生成: #{report.id}, "
                    f"日期={report.report_date.date()}"
                )
                self._last_auto_run = datetime.now()
        except Exception as e:
            logger.exception(f"[scheduler] 日报生成失败: {e}")

        # 安排下一次
        if self._running:
            self._schedule_next()

    def trigger_now(self):
        """立即手动触发一次日报生成（不等待定时）。"""
        try:
            from ktem.db.engine import engine as db_engine

            with Session(db_engine) as session:
                report = generate_daily_report(
                    session,
                    user_id=self.user_id,
                    project_id=self.project_id,
                )
                logger.info(
                    f"[scheduler] 手动触发日报: #{report.id}, "
                    f"日期={report.report_date.date()}"
                )
                return report
        except Exception as e:
            logger.exception(f"[scheduler] 手动触发日报失败: {e}")
            raise

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def last_auto_run(self) -> Optional[datetime]:
        return self._last_auto_run


def get_scheduler() -> Optional[_DailyReportScheduler]:
    """获取全局调度器实例。"""
    return _scheduler_instance


def init_scheduler(
    hour: int = 22,
    minute: int = 0,
    user_id: str = "default",
    project_id: Optional[int] = None,
) -> _DailyReportScheduler:
    """初始化管理器并启动。

    注意：此函数幂等，多次调用不会重复创建调度器。
    """
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = _DailyReportScheduler(
            hour=hour,
            minute=minute,
            user_id=user_id,
            project_id=project_id,
        )
        _scheduler_instance.start()
    return _scheduler_instance


def shutdown_scheduler():
    """关闭调度器（应用退出时调用）。"""
    global _scheduler_instance
    if _scheduler_instance is not None:
        _scheduler_instance.stop()
        _scheduler_instance = None
