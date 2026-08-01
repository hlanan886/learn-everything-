"""chat 路由冒烟测试."""
from __future__ import annotations


def test_chat_endpoint_returns_friendly_when_no_key(client):
    """未配置 API Key 时，POST /api/chat/ 应返回友好提示（200），而非 500."""
    resp = client.post(
        "/api/chat/",
        json={"project_id": 1, "node_id": 1, "message": "你好", "mode": "chat"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "reply" in data
    assert data["mode"] == "chat"


def test_chat_stream_endpoint_exists(client):
    """SSE 流式端点应可达（未配 key 时返回友好流）."""
    resp = client.post(
        "/api/chat/stream",
        json={"project_id": 1, "node_id": 1, "message": "你好", "mode": "chat"},
    )
    assert resp.status_code == 200


def test_config_status_endpoint(client):
    """LLM 配置状态端点应返回 configured 字段."""
    resp = client.get("/api/config/llm/status")
    assert resp.status_code == 200
    assert "configured" in resp.json()
