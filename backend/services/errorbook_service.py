"""ErrorBook 业务逻辑服务层。

从 ErrorBookPage 抽取所有业务方法，适配 Session 参数，返回纯 Python 对象/字典，
不包含 Gradio 组件。
"""

from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy.orm import Session
from sqlmodel import Session, select

from learning_ext.db.models import QuizAttempt, QuizQuestion, KnowledgeNode
from learning_ext.errors.service import get_error_attempts, get_error_stats

logger = logging.getLogger(__name__)


def _load_errors(db: Session, project_id: Optional[int]) -> dict:
    """加载错题列表和统计，返回包含 count_md、stats_md、error_md 的 dict。

    Args:
        db: DB session
        project_id: 项目 ID（None 表示所有项目）

    Returns:
        {count_md, stats_md, error_md}
    """
    try:
        errors = get_error_attempts(db, user_id="default", project_id=project_id, limit=100)
        stats = get_error_stats(db, user_id="default", project_id=project_id)

        # 错误计数
        total = stats.get("total", 0)
        week = stats.get("week_count", 0)
        count_md = (
            f"**累计错题**: {total} 题 | **近7天**: {week} 题"
            if total > 0
            else "*暂无错题记录*"
        )

        # 统计信息
        by_node = stats.get("by_node", [])
        if by_node:
            stats_lines = ["### 各知识点错题分布"]
            for item in sorted(by_node, key=lambda x: x["count"], reverse=True)[:10]:
                stats_lines.append(f"- [{item['code']}] {item['title']}: **{item['count']}** 道错题")
            stats_md = "\n".join(stats_lines)
        else:
            stats_md = "*暂无统计数据*"

        # 错题列表
        if not errors:
            error_md = "\n✅ **太棒了！暂无错题记录。**"
        else:
            lines = []
            for i, e in enumerate(errors[:20], 1):
                qtype_icon = {"choice": "🔘", "fill": "✏️", "short": "📝", "practice": "🧪"}.get(e.get("qtype", ""), "❓")
                lines.append(f"### {i}. {qtype_icon} {e['question'][:100]}")
                lines.append(f"\n- **你的答案**: {e['your_answer']}")
                lines.append(f"- **正确答案**: {e['correct_answer']}")
                if e.get("node_code"):
                    lines.append(f"- **知识点**: [{e['node_code']}] {e['node_title']}")
                if e.get("feedback"):
                    lines.append(f"- **解析**: {e['feedback'][:200]}")
                lines.append("")
            error_md = f"共 {len(errors)} 道错题（显示最近 20 道）\n\n" + "\n".join(lines)

        return {
            "count_md": count_md,
            "stats_md": stats_md,
            "error_md": error_md,
        }
    except Exception as e:
        logger.exception("加载错题失败")
        return {
            "count_md": f"❌ 加载失败: {e}",
            "stats_md": "",
            "error_md": "",
        }
