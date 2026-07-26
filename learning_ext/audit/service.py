"""审计账本服务：持久化审计记录，追踪内容质量趋势。"""

from __future__ import annotations

import logging
import re
from typing import Optional

from sqlmodel import Session, col, select

from learning_ext.db.models import AuditLog

logger = logging.getLogger(__name__)


def parse_score_from_report(report: str) -> float:
    """从审计报告 markdown 中提取覆盖率评分 (0-100)。"""
    # 匹配 "覆盖率评分：XX" 或 "覆盖率评分：XX/100"
    match = re.search(r"覆盖率评分[：:]\s*(\d+)", report)
    if match:
        return min(float(match.group(1)), 100.0)
    # 匹配 "## 结论" 后的数字
    match = re.search(r"\d+\s*/\s*100", report)
    if match:
        try:
            parts = match.group().split("/")
            return min(float(parts[0]) / float(parts[1]) * 100, 100.0)
        except (ValueError, ZeroDivisionError):
            pass
    return 0.0


def run_audit_and_record(
    session: Session,
    node_id: int,
    project_id: Optional[int] = None,
    user_id: str = "default",
    audit_type: str = "content",
    audit_fn=None,  # callable(session, node_id) -> str (report)
) -> tuple[str, AuditLog]:
    """执行审计 → 解析分数 → 写入 AuditLog → 返回 (report, log)。

    Args:
        session: DB session
        node_id: 节点 ID
        project_id: 项目 ID
        user_id: 用户 ID
        audit_type: "content" | "roadmap"
        audit_fn: 审计函数，接收 (session, node_id) 返回报告字符串
    """
    if audit_fn is None:
        from learning_ext.progress.audit import audit_node_content

        audit_fn = audit_node_content

    report = audit_fn(session, node_id)
    score = parse_score_from_report(report)

    # 一句话总结
    summary = ""
    for line in report.split("\n"):
        line = line.strip()
        if "是否适合直接学习" in line or "一句话判断" in line:
            summary = line[:200]
            break
    if not summary:
        summary = f"覆盖率评分: {score:.0f}/100"

    log = AuditLog(
        user_id=user_id,
        project_id=project_id,
        node_id=node_id,
        audit_type=audit_type,
        score=score,
        summary=summary,
        full_report=report,
    )
    session.add(log)
    session.commit()
    session.refresh(log)
    return report, log


def get_audit_history(
    session: Session,
    user_id: str = "default",
    project_id: Optional[int] = None,
    node_id: Optional[int] = None,
    limit: int = 50,
) -> list[AuditLog]:
    """获取审计历史记录。"""
    stmt = (
        select(AuditLog)
        .where(col(AuditLog.user_id) == user_id)
        .order_by(col(AuditLog.created_at).desc())
        .limit(limit)
    )
    if project_id is not None:
        stmt = stmt.where(col(AuditLog.project_id) == project_id)
    if node_id is not None:
        stmt = stmt.where(col(AuditLog.node_id) == node_id)
    return list(session.exec(stmt).all())


def get_quality_trend(
    session: Session,
    node_id: int,
    limit: int = 20,
) -> list[dict]:
    """获取某节点历次审计评分趋势。"""
    stmt = (
        select(AuditLog)
        .where(col(AuditLog.node_id) == node_id)
        .where(col(AuditLog.score).isnot(None))
        .order_by(col(AuditLog.created_at).asc())
        .limit(limit)
    )
    rows = list(session.exec(stmt).all())
    return [
        {
            "date": r.created_at.strftime("%m-%d"),
            "score": r.score,
            "summary": r.summary,
        }
        for r in rows
    ]
