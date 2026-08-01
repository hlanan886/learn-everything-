"""路线质量审计 + 确认门测试."""
from __future__ import annotations


def test_roadmap_quality_rejects_bad():
    """明显不合格的路线（节点过少/缺阶段）应被审计标记为低分."""
    from learning_ext.path_generator.service import _check_roadmap_quality

    bad = {
        "stages": [{"stage": "base", "goal": "g"}],
        "nodes": [{"code": "1", "title": "t", "description": "太短"}],
    }
    res = _check_roadmap_quality(bad, "测试")
    assert res["score"] < 80  # 低于确认门阈值


def test_roadmap_quality_passes_good():
    """结构完整的路线应达到确认门阈值."""
    from learning_ext.path_generator.service import _check_roadmap_quality

    good = {
        "stages": [
            {"stage": "base", "goal": "g"},
            {"stage": "strengthen", "goal": "g"},
            {"stage": "sprint", "goal": "g"},
        ],
        "nodes": [
            {"code": "1", "title": "概念一", "description": "学习核心概念一，理解原理和用途，掌握基本操作", "stage": "base", "est_hours": 2, "difficulty": 1, "prerequisites": []},
            {"code": "2", "title": "概念二", "description": "学习核心概念二，理解原理和用途，掌握基本操作", "stage": "base", "est_hours": 2, "difficulty": 2, "prerequisites": ["1"]},
            {"code": "3", "title": "概念三", "description": "学习核心概念三，理解原理和用途，掌握基本操作", "stage": "base", "est_hours": 2, "difficulty": 2, "prerequisites": ["2"]},
            {"code": "4", "title": "实践项目", "description": "完成一个综合实践项目，巩固所学知识", "stage": "strengthen", "est_hours": 4, "difficulty": 3, "prerequisites": ["3"]},
            {"code": "5", "title": "进阶专题", "description": "深入研究进阶专题，掌握高级应用", "stage": "strengthen", "est_hours": 3, "difficulty": 4, "prerequisites": ["4"]},
            {"code": "6", "title": "综合实战", "description": "完成综合实战项目，检验学习成果", "stage": "sprint", "est_hours": 5, "difficulty": 4, "prerequisites": ["5"]},
            {"code": "7", "title": "查漏补缺", "description": "系统复习查漏补缺，巩固薄弱环节", "stage": "sprint", "est_hours": 3, "difficulty": 3, "prerequisites": ["6"]},
            {"code": "8", "title": "总结复盘", "description": "总结复盘学习成果，规划下一步", "stage": "sprint", "est_hours": 2, "difficulty": 2, "prerequisites": ["7"]},
        ],
    }
    res = _check_roadmap_quality(good, "测试")
    assert res["score"] >= 80


def test_replace_roadmap_confirm_gate(client):
    """确认门：低分路线 PUT 应被 400 拒绝."""
    # 建项目
    p = client.post("/api/projects", json={"title": "测试", "topic": "测试主题"})
    pid = p.json()["id"]

    bad = {
        "stages": [{"stage": "base", "goal": "g"}],
        "nodes": [{"code": "1", "title": "t", "description": "太短"}],
    }
    resp = client.put(f"/api/projects/{pid}/roadmap", json={"roadmap": bad})
    assert resp.status_code == 400
    assert "audit" in resp.json()["detail"]

    # 清理
    client.delete(f"/api/projects/{pid}")
