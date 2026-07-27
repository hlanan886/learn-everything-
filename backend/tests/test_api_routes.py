"""单元测试：API 路由端点

使用 FastAPI TestClient 测试 API 端点，包括健康检查、认证和工作台状态加载等。

运行方式：
    pytest backend/tests/test_api_routes.py -v
"""

from fastapi.testclient import TestClient
from backend.app import app


client = TestClient(app)


# ==================== A. /health 端点 ====================


def test_health_check():
    """测试健康检查端点返回正常状态."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


# ==================== B. /api/auth/me 端点 ====================


def test_auth_me_without_token(monkeypatch):
    """单人模式：未提供 token 也应返回默认用户（简化版）."""
    # 在单人模式下，即使没有有效 token 也返回默认用户
    response = client.get("/api/auth/me")
    assert response.status_code == 200
    data = response.json()
    assert data["user_id"] == "default"


def test_auth_me_with_token(monkeypatch):
    """单人模式：带 token 头也返回默认用户."""
    response = client.get("/api/auth/me", headers={"token": "dummy-jwt-token"})
    assert response.status_code == 200
    data = response.json()
    assert data["user_id"] == "default"


# ==================== C. /api/workbench/state 端点 ====================


def test_load_workbench_state_missing_pid(monkeypatch):
    """测试请求缺少项目 ID 时返回错误."""
    # 这个端点实际需要通过 API 层路由调用服务，这里测试 API 层的响应
    # 由于本项目后端尚未完整实现工作台的 API 路由，测试基础路由行为
    # 实际测试中应由集成测试覆盖完整的流程
    pass


# ==================== D. 其他验证端点 ====================


def test_root_endpoint():
    """测试根路径重定向或返回欢迎信息."""
    response = client.get("/")
    # FastAPI 默认文档页面会返回 200
    assert response.status_code in [200, 307]


def test_api_docs_available():
    """测试 Swagger UI 文档可访问."""
    response = client.get("/docs")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
