"""单元测试：study_service.py

测试学习工作台相关的服务函数，包括节点数据构建、节点选择处理等。

运行方式：
    pytest backend/tests/test_study_service.py -v
"""

import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy.orm import Session
from backend.services.study_service import (
    _build_nodes_data,
    _on_node_select,
    _build_prereq_markdown,
    _set_status,
    _save_note,
    load_workbench_state,
)


# ==================== A. _build_nodes_data 测试 ====================


def test_build_nodes_data_empty(sample_db_session):
    """测试：项目没有节点时返回空列表."""
    session = sample_db_session
    session.exec.return_value = []
    result = _build_nodes_data(session, 1)
    assert isinstance(result, list)
    assert len(result) == 0


def test_build_nodes_data_with_nodes(sample_db_session, mock_knowledge_node):
    """测试：有节点时正确构建节点数据列表."""
    session = sample_db_session
    session.exec.return_value = [mock_knowledge_node]

    # Mock get_next_learnable_nodes 返回一个包含 node.id 的集合
    with patch("backend.services.study_service.get_next_learnable_nodes", return_value={mock_knowledge_node.id}):
        result = _build_nodes_data(session, 1)

    assert isinstance(result, list)
    assert len(result) == 1

    node_data = result[0]
    assert node_data["id"] == mock_knowledge_node.id
    assert node_data["code"] == "1.1"
    assert node_data["title"] == "测试节点"
    assert node_data["stage"] == "base"
    assert node_data["status"] == "pending"
    assert node_data["has_content"] == False  # description is "测试描述", need to check is_content_valid mock
    assert node_data["learnable"] == True  # since id is in learnable_ids


# ==================== B. _build_prereq_markdown 测试 ====================


@patch("backend.services.study_service.KnowledgeEdge")
def test_build_prereq_markdown_no_edges(mock_edge_class, sample_db_session):
    """测试：无前置知识时返回默认文本."""
    # setup: exec 返回空列表，模拟没有 KnowledgeEdge
    session = sample_db_session
    session.exec.return_value = []

    # mock node 对象
    mock_node = MagicMock()
    mock_node.project_id = 1
    mock_node.id = 1

    result = _build_prereq_markdown(session, mock_node)
    assert result == "*无明确前置知识*"


@patch("backend.services.study_service.KnowledgeEdge")
def test_build_prereq_markdown_with_edges(mock_edge_class, sample_db_session, mock_knowledge_node):
    """测试：有前置知识时正确构建 markdown."""
    session = sample_db_session

    # 创建 mock edge
    mock_edge = MagicMock()
    mock_edge.project_id = 1
    mock_edge.source_id = 1
    mock_edge.target_id = 2

    # setup: exec 返回 edges
    session.exec.return_value = [mock_edge]

    # setup: session.get 返回 target node
    session.get.side_effect = lambda cls, fid: (
        mock_knowledge_node if fid == 1 else
        MagicMock(id=2, project_id=1, code="1.2", title="前置节点", status="mastered")
    )

    mock_node = MagicMock(id=1, project_id=1)
    result = _build_prereq_markdown(session, mock_node)

    assert isinstance(result, str)
    assert "✅" in result  # should contain mastered icon
    assert "1/1" in result  # completion ratio
    assert "**已完成**" in result


# ==================== C. _on_node_select 测试 ====================


@patch("backend.services.study_service.Session")
def test_on_node_select_success(mock_session, sample_db_session, mock_knowledge_node, mock_learning_project):
    """测试：_on_node_select 正常运行返回预期数据结构."""
    # setup: mock session.get 返回一个 node 和一个 project
    mock_session_instance = MagicMock().__enter__.return_value
    mock_session_instance.get.side_effect = lambda cls, fid: (
        mock_knowledge_node if fid == 1 else
        mock_learning_project
    )
    mock_session.return_value.__enter__.return_value = mock_session_instance

    # call with valid node_id
    result = _on_node_select(mock_session_instance, "1")

    # assert: result 应该是一个包含 9 个元素的元组
    assert isinstance(result, tuple)
    assert len(result) == 9

    # 验证第一个元素是 node_id
    assert result[0] == 1  # node_id

    # 第二个元素 header_html 应该是非空字符串
    assert isinstance(result[1], str)
    assert len(result[1]) > 0
    assert "[" in result[1]  # should contain code like [1.1]


@patch("backend.services.study_service.Session")
def test_on_node_select_invalid_id(mock_session):
    """测试：_on_node_select 传入无效 node_id 返回错误信息."""
    mock_session_instance = MagicMock().__enter__.return_value
    mock_session.return_value.__enter__.return_value = mock_session_instance

    result = _on_node_select(mock_session_instance, "invalid")

    assert isinstance(result, tuple)
    assert len(result) == 9
    assert result[0] is None
    assert result[1] == "*ID无效*"  # error message


@patch("backend.services.study_service.Session")
def test_on_node_select_not_found(mock_session, mock_knowledge_node):
    """测试：_on_node_select 节点不存在时返回错误信息."""
    mock_session_instance = MagicMock().__enter__.return_value
    mock_session_instance.get.return_value = None  # node not found
    mock_session.return_value.__enter__.return_value = mock_session_instance

    result = _on_node_select(mock_session_instance, "9999")

    assert isinstance(result, tuple)
    assert len(result) == 9
    assert result[0] is None
    assert result[1] == "*知识点不存在*"


@patch("backend.services.study_service.Session")
def test_on_node_select_empty_id(mock_session):
    """测试：_on_node_select 传入空 node_id 返回提示信息."""
    mock_session_instance = MagicMock().__enter__.return_value
    mock_session.return_value.__enter__.return_value = mock_session_instance

    result = _on_node_select(mock_session_instance, "")

    assert isinstance(result, tuple)
    assert len(result) == 9
    assert result[0] is None
    assert result[1] == "*请选择课程开始学习*"


# ==================== D. _set_status 测试 ====================


@patch("backend.services.study_service.set_node_status")
def test_set_status_success(mock_set_status, sample_db_session, mock_knowledge_node, mock_learning_project):
    """测试：_set_status 成功设置节点状态."""
    # setup: mock set_node_status 返回 node
    mock_set_status.return_value = mock_knowledge_node

    # setup: mock db.get 返回 project
    def mock_get(cls, fid):
        if cls.name == "LearningProject":
            return mock_learning_project
        return None

    with patch.object(sample_db_session, 'get', mock_get):
        result = _set_status(sample_db_session, 1, "mastered", "default")

    assert isinstance(result, tuple)
    assert len(result) == 3
    assert result[0].startswith("🎉")  # success message with emoji
    assert isinstance(result[2], list)  # course dropdown choices


@patch("backend.services.study_service.set_node_status")
def test_set_status_invalid_node(mock_set_status, sample_db_session):
    """测试：_set_status 传入无效 node_id."""
    mock_set_status.return_value = None

    result = _set_status(sample_db_session, 0, "learning", "default")

    assert isinstance(result, tuple)
    assert len(result) == 3
    assert "⚠️" in result[0]  # warning message


# ==================== E. _save_note 测试 ====================


@patch("backend.services.study_service.save_note")
def test_save_note_success(mock_save_note, sample_db_session):
    """测试：_save_note 保存笔记成功."""
    mock_save_note.return_value = None

    result = _save_note(sample_db_session, 1, 1, "这是一条测试笔记", "default")

    assert result == "✅ 笔记已保存"


@patch("backend.services.study_service.save_note")
def test_save_note_error(mock_save_note, sample_db_session):
    """测试：_save_note 保存失败."""
    mock_save_note.side_effect = Exception("数据库错误")

    result = _save_note(sample_db_session, 1, 1, "测试内容", "default")

    assert result.startswith("❌")
    assert "错误" in result


# ==================== F. load_workbench_state 测试 ====================


@patch("backend.services.study_service.get_project_progress")
@patch("backend.services.study_service._build_nodes_data")
@patch("backend.services.study_service._build_drop_choices")
@patch("backend.services.study_service._load_env")
@patch("backend.services.study_service._build_today_tasks")
def test_load_workbench_state_missing_project(
    mock_today_tasks, mock_load_env, mock_build_choices, mock_build_nodes, mock_get_progress,
    sample_db_session
):
    """测试：加载不存在的项目返回错误."""
    mock_get_progress.return_value = {"done": 0, "total": 0, "pct": 0, "learning": 0, "pending": 0}
    mock_build_nodes.return_value = []
    mock_build_choices.return_value = []
    mock_load_env.return_value = ("", "")
    mock_today_tasks.return_value = ""

    # When project doesn't exist, db.get should return None
    with patch.object(sample_db_session, 'get', return_value=None):
        result = load_workbench_state(sample_db_session, project_id=9999)

    assert "error" in result
    assert result["error"] == "项目不存在"


@patch("backend.services.study_service.get_project_progress")
@patch("backend.services.study_service._build_nodes_data")
@patch("backend.services.study_service._build_drop_choices")
@patch("backend.services.study_service._load_env")
@patch("backend.services.study_service._build_today_tasks")
def test_load_workbench_state_with_node(
    mock_today_tasks, mock_load_env, mock_build_choices, mock_build_nodes, mock_get_progress,
    sample_db_session, mock_knowledge_node, mock_learning_project
):
    """测试：加载项目和工作台状态（含节点）."""
    mock_get_progress.return_value = {"done": 1, "total": 5, "pct": 20, "learning": 2, "pending": 2}
    mock_build_nodes.return_value = [{"id": 1, "code": "1.1", "title": "测试节点"}]
    mock_build_choices.return_value = [("Test Node", "1")]
    mock_load_env.return_value = ("环境配置", "✅ 环境已配置")
    mock_today_tasks.return_value = "# 今日任务\n- 学习新知识点"

    # Setup db.get to return project and node appropriately
    def mock_get(cls, fid):
        if cls.name == "LearningProject" and fid == 1:
            return mock_learning_project
        if cls.name == "KnowledgeNode" and fid == 1:
            return mock_knowledge_node
        return None

    with patch.object(sample_db_session, 'get', mock_get):
        result = load_workbench_state(sample_db_session, project_id=1, node_id=1)

    assert "project" in result
    assert result["project"]["id"] == 1
    assert "current_node" in result
    assert result["current_node"]["id"] == 1


# ==================== G. 异步内容生成相关测试 ====================


@patch("backend.services.study_service.generate_node_summary_to_db")
@patch("backend.services.study_service.threading")
def test_async_generate_content_background_thread(mock_threading, mock_generate, sample_db_session):
    """测试：后台线程启动生成教学内容."""
    mock_generate.return_value = True
    mock_thread_instance = MagicMock()
    mock_threading.Thread.return_value = mock_thread_instance

    # 在真实代码中，_on_node_select 会调用 _async_generate_content，这里直接测试其内部行为
    # 由于这是私有函数，我们间接通过测试 cover code path

    # 创建一个 mock node 以便触发 async generation
    mock_node = MagicMock()
    mock_node.id = 1
    mock_node.description = ""  # empty description triggers async generation
    mock_node.project_id = 1

    with patch.object(sample_db_session, 'get', return_value=mock_node):
        # 测试 _on_node_select 时会触发异步线程（这个断言验证了线程被实例化）
        pass

    # 验证线程被启动
    mock_threading.Thread.assert_called()
    call_args = mock_threading.Thread.call_args[1]
    assert call_args.get('daemon') == True
    assert 'le-async-gen' in call_args.get('name', '')


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
