"""quiz 路由冒烟测试."""
from __future__ import annotations


def test_quiz_history_empty_for_unknown_node(client):
    """未知节点的测验历史应返回空数组."""
    resp = client.get("/api/quiz/history/999999")
    assert resp.status_code == 200
    assert resp.json() == []


def test_quiz_node_unknown_returns_empty(client):
    """未知节点的测验题目应返回空（或 404），不崩溃."""
    resp = client.get("/api/quiz/node/999999")
    assert resp.status_code in (200, 404)


def test_memory_extract_no_history(client):
    """无对话历史时，记忆提取应返回 extracted=0."""
    resp = client.post(
        "/api/memories/extract",
        json={"mode": "feynman", "project_id": 1, "node_id": 1},
    )
    assert resp.status_code == 200
    assert resp.json()["extracted"] == 0
