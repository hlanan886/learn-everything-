"""pytest fixture configuration for backend tests."""

import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy.orm import Session
from backend.services.study_service import _build_nodes_data


@pytest.fixture
def sample_db_session():
    """创建一个 mock SQLAlchemy Session，用于单元测试。"""
    session = MagicMock(spec=Session)
    return session


@pytest.fixture
def mock_knowledge_node():
    """创建一个 mock KnowledgeNode 对象，用于测试构建节点数据。"""
    node = MagicMock()
    node.id = 1
    node.project_id = 1
    node.code = "1.1"
    node.title = "测试节点"
    node.description = "测试描述"
    node.stage = "base"
    node.status = "pending"
    node.mastery = 0.0
    node.est_hours = 2.0
    node.difficulty = 3
    return node


@pytest.fixture
def mock_learning_project():
    """创建一个 mock LearningProject 对象。"""
    proj = MagicMock()
    proj.id = 1
    proj.title = "测试项目"
    proj.topic = "计算机科学"
    return proj


@pytest.fixture
def mock_session_with_nodes(sample_db_session, mock_knowledge_node):
    """配置一个包含节点的 mock session。"""
    sample_db_session.exec.return_value = [mock_knowledge_node]
    return sample_db_session


@patch("backend.deps.get_session")
def mock_db_session(mock_get, sample_db_session):
    """替换 deps.get_session 返回我们的 mock session。"""
    mock_get.return_value.__enter__.return_value = sample_db_session
    yield sample_db_session


@patch("learning_ext.llm.chat")
def mock_llm_chat(mock_chat):
    """Mock LLM 聊天函数，避免真实的网络请求。"""
    mock_chat.return_value = "这是模拟的 AI 回复内容。"
    yield mock_chat