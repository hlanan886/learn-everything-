from __future__ import annotations
"""看板统计路由."""
from fastapi import APIRouter
from typing import Dict, Any
from datetime import datetime

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

@router.get("/stats")
def get_dashboard_stats() -> Dict[str, Any]:
    """获取看板统计指标."""
    return {
        "total_projects": 0, "total_nodes": 0, "due_cards_today": 0,
        "recent_projects": [],
        "timestamp": datetime.utcnow().isoformat()
    }
