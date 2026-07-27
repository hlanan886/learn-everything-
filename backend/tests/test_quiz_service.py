"""单元测试：quiz_service.py

测试查漏补缺测验服务函数，包括测验生成、答案批改等。

运行方式：
    pytest backend/tests/test_quiz_service.py -v
"""

import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy.orm import Session
from backend.services.quiz_service import (
    _generate_quiz,
    _submit_answer,
    _check_complete,
    _analyze_weakness,
    _review_wrong,
    _load_projects,
)


# ==================== A. _generate_quiz 测试 ====================


def test_generate_quiz_returns_questions(sample_db_session):
    """测试 generate_quiz 返回包含题目列表的结果."""
    # mock 数据库和外部 quiz.service.generate_quiz
    with patch("backend.services.quiz_service.generate_quiz") as mock_gen:
        mock_quiz_obj = MagicMock()
        mock_quiz_obj.id = 123
        mock_gen.return_value = mock_quiz_obj

        # mock QuizQuestion 的查询结果
        mock_question = MagicMock(id=1, qtype="choice", stem="What is 2+2?", options='["3", "4", "5"]', explanation="2+2=4")
        with patch("backend.services.quiz_service.Session") as mock_sess_cls:
            mock_sess_instance = MagicMock().__enter__.return_value
            mock_sess_instance.exec.return_value.__iter__.return_value = [mock_question]
            mock_sess_cls.return_value.__enter__ = lambda self: mock_sess_instance

            result = _generate_quiz(sample_db_session, project_id=1, count=1, qtype="choice")

            assert result["quiz_id"] == 123
            assert len(result["questions"]) == 1
            assert result["questions"][0]["stem"] == "What is 2+2?"
            assert result["questions"][0]["options"] == ["3", "4", "5"]


def test_generate_quiz_with_error(sample_db_session):
    """测试 generate_quiz 在生成失败时返回错误信息."""
    with patch("backend.services.quiz_service.generate_quiz") as mock_gen:
        mock_gen.side_effect = Exception("生成失败")

        result = _generate_quiz(sample_db_session, project_id=1, count=5, qtype="mixed")

        assert "error" in result
        assert "生成失败" in str(result["error"])


def test_generate_quiz_no_nodes(sample_db_session):
    """测试没有可选题目的项目返回空结果."""
    with patch("backend.services.quiz_service.get_root_cause_weak_nodes", return_value=[]):
        with patch.object(sample_db_session, 'exec', return_value=lambda x: []):
            result = _generate_quiz(sample_db_session, project_id=1, count=5, qtype="mixed")

            assert "error" in result
            assert "暂无可出题" in result["error"]


# ==================== B. _submit_answer 测试 ====================


def test_grade_answer_correct():
    """测试 grade_answer 正确判断正确答案（实际是调用外部 service）."""
    with patch("learning_ext.quiz.service.grade_answer") as mock_grade:
        mock_attempt = MagicMock(is_correct=True, feedback="正确解答！", error_type=None, error_detail=None)
        mock_grade.return_value = mock_attempt

        result = _submit_answer(
            db=MagicMock(),
            quiz_id=1,
            q_idx=0,
            questions=[{"id": 1, "qtype": "choice", "stem": "What is 2+2?", "options": ["3", "4", "5"]}],
            answers={},
            answer_text="4",
            choice_val=None,
            client_timer_start_ms=1000,
        )

        assert result["is_correct"] is True
        assert "正确" in result["feedback"] or "Correct" in result["feedback"]


def test_grade_answer_wrong():
    """测试 grade_answer 错误判断时返回错误信息."""
    with patch("learning_ext.quiz.service.grade_answer") as mock_grade:
        mock_attempt = MagicMock(is_correct=False, feedback="答案不正确", error_type="calculation_error", error_detail="计算有误")
        mock_grade.return_value = mock_attempt

        result = _submit_answer(
            db=MagicMock(),
            quiz_id=1,
            q_idx=0,
            questions=[{"id": 1, "qtype": "choice", "stem": "What is 2+2?", "options": ["3", "4", "5"]}],
            answers={},
            answer_text="3",
            choice_val=None,
            client_timer_start_ms=1000,
        )

        assert result["is_correct"] is False
        assert result["error_type"] == "calculation_error"
        assert "错误" in result["result"] or "❌" in result["result"]


def test_submit_answer_empty_input(sample_db_session):
    """测试提交空白答案."""
    with patch("learning_ext.quiz.service.grade_answer") as mock_grade:
        mock_grade.return_value = MagicMock(is_correct=False, feedback="请输入答案", error_type=None, error_detail=None)

        result = _submit_answer(
            db=sample_db_session,
            quiz_id=1,
            q_idx=0,
            questions=[{"id": 1, "qtype": "choice", "stem": "Test", "options": ["A", "B"]}],
            answers={},
            answer_text="",
            choice_val=None,
            client_timer_start_ms=1000,
        )

        assert result["is_correct"] is False
        assert "请输入答案" in result["feedback"]


def test_submit_answer_invalid_question_index(sample_db_session):
    """测试提交无效的题目索引."""
    result = _submit_answer(
        db=sample_db_session,
        quiz_id=1,
        q_idx=99,
        questions=[{"id": 1, "qtype": "choice", "stem": "Test", "options": ["A", "B"]}],
        answers={},
        answer_text="A",
        choice_val=None,
        client_timer_start_ms=1000,
    )

    assert result["is_correct"] is False
    assert "无效的题目索引" in result["feedback"]


# ==================== C. _check_complete 测试 ====================


def test_check_complete_not_all_answered(sample_db_session):
    """测试尚未完成所有题目时的检查结果."""
    questions = [{"id": 1}, {"id": 2}]
    answers = {1: "answer1"}  # 只答了一题

    result = _check_complete(q_idx=1, questions=answers, answers=answers, db=sample_db_session)

    assert result["total"] == 2
    assert result["answered"] < result["total"]
    assert result["score"] == ""  # 未完成前不显示分数


def test_check_complete_all_answered(sample_db_session):
    """测试完成所有题目后的检查结果."""
    questions = [{"id": 1}, {"id": 2}, {"id": 3}]
    answers = {1: "a", 2: "b", 3: "c"}

    # Mock QuizAttempt 的查询
    with patch.object(sample_db_session, 'exec', return_value=lambda x: []):
        result = _check_complete(q_idx=3, questions=questions, answers=answers, db=sample_db_session)

        assert result["total"] == 3
        assert result["correct_count"] == 0  # all mocked, so incorrect for this test
        assert result["score"] != ""  # should have score when complete


# ==================== D. _analyze_weakness 测试 ====================


@patch("learning_ext.memory.extractor.extract_from_quiz_completion")
def test_analyze_weakness_extract_memories(mock_extract, sample_db_session):
    """测试分析薄弱点并提取记忆."""
    mock_extract.return_value = 5

    # Mock attempts query
    mock_attempt1 = MagicMock(is_correct=True, feedback="Good", question_id=1, response_time_ms=5000)
    mock_attempt2 = MagicMock(is_correct=False, feedback="Wrong", question_id=2, error_type="concept_gap", response_time_ms=8000)
    sample_db_session.exec.return_value = __import__('list')([mock_attempt1, mock_attempt2])

    with patch.object(sample_db_session, 'get', return_value=MagicMock(stem="Test question")):
        result = _analyze_weakness(sample_db_session)

        assert "已提取 5 条学习记忆" in result
        assert "概念盲区" in result  # should detect concept_gap error type


def test_analyze_weakness_empty(sample_db_session):
    """测试没有错题记录时的分析."""
    sample_db_session.exec.return_value = lambda x: []

    with patch.object(sample_db_session, 'get', return_value=None):
        result = _analyze_weakness(sample_db_session)

        assert "暂无错题" not in result or "记忆提取" in result  # returns normal analysis message


# ==================== E. _review_wrong 测试 ====================


@patch("learning_ext.db.models.QuizAttempt")
def test_review_wrong_has_errors(mock_qa, sample_db_session):
    """测试有错题记录时展示错题回顾."""
    mock_attempts = [
        MagicMock(question_id=1, stem="Question 1", user_answer="MyAnswer", error_type="concept_gap", response_time_ms=6000, feedback="Explanation"),
        MagicMock(question_id=2, stem="Question 2", user_answer="Another", error_type="calculation_error", response_time_ms=4000, feedback="Second explanation"),
    ]

    # Mock session execution to return wrong attempts
    def exec_mock(query):
        class Result:
            def __iter__(self):
                return iter(mock_attempts)
        return Result()

    sample_db_session.exec.return_value = exec_mock(None)
    sample_db_session.get.side_effect = lambda cls, fid: MagicMock(stem=f"Question {fid}") if fid else None

    result = _review_wrong(sample_db_session)

    assert "## ❌ 错题回顾" in result
    assert "共 2 道错题" in result
    assert "概念盲区" in result
    assert "计算失误" in result


def test_review_wrong_no_errors(sample_db_session):
    """测试没有错题记录."""
    sample_db_session.exec.return_value = lambda x: []

    result = _review_wrong(sample_db_session)

    assert "暂无错题记录" in result


# ==================== F. _load_projects 测试 ====================


def test_load_projects(sample_db_session):
    """测试加载项目列表."""
    # Mock LearningProject
    mock_proj1 = MagicMock(id=1, title="Python 编程基础")
    mock_proj2 = MagicMock(id=2, title="数据科学入门")

    def exec_mock(query):
        class Result:
            def __iter__(self):
                return iter([mock_proj2, mock_proj1])  # sorted by desc id
        return Result()

    sample_db_session.exec.return_value = exec_mock(None)

    result = _load_projects(sample_db_session)

    assert isinstance(result, list)
    assert len(result) == 2
    assert "#2 数据科学入门" in str(result[0][0])
    assert "#1 Python 编程基础" in str(result[1][0])


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
