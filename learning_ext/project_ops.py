from __future__ import annotations

from typing import Any

from sqlmodel import Session, select

from learning_ext.db.models import (
    AuditLog,
    Card,
    DailyReport,
    KnowledgeEdge,
    KnowledgeNode,
    LearningProject,
    NodeNote,
    NodeResource,
    ProgressRecord,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    ReviewLog,
    Task,
)
from learning_ext.memory.conversation import ConversationMessage, ConversationSession
from learning_ext.memory.provider import Memory


def _delete_rows(session: Session, rows: list[Any]) -> int:
    for row in rows:
        session.delete(row)
    return len(rows)


def _ids(rows: list[Any]) -> list[int]:
    return [row.id for row in rows if row.id is not None]


def _dedupe_by_id(rows: list[Any]) -> list[Any]:
    seen: set[int] = set()
    result = []
    for row in rows:
        if row.id is None or row.id not in seen:
            result.append(row)
            if row.id is not None:
                seen.add(row.id)
    return result


def clear_project_learning_data(
    session: Session, project_id: int, *, commit: bool = True, user_id: Optional[str] = None
) -> dict:
    """清理指定项目的所有学习数据。

    Args:
        session: DB session
        project_id: 项目 ID
        commit: 是否自动 commit
        user_id: 可选，按 user_id 过滤清理（不传则清理所有用户的数据）
    """
    project = session.get(LearningProject, project_id)
    if project is None:
        raise ValueError(f"Project {project_id} not found")

    nodes = list(
        session.exec(
            select(KnowledgeNode).where(KnowledgeNode.project_id == project_id)
        ).all()
    )
    node_ids = _ids(nodes)

    cards = list(session.exec(select(Card).where(Card.project_id == project_id)).all())
    if node_ids:
        cards.extend(
            session.exec(select(Card).where(Card.node_id.in_(node_ids))).all()
        )
        cards = _dedupe_by_id(cards)
    card_ids = _ids(cards)

    quizzes = list(
        session.exec(select(Quiz).where(Quiz.project_id == project_id)).all()
    )
    if node_ids:
        quizzes.extend(
            session.exec(select(Quiz).where(Quiz.node_id.in_(node_ids))).all()
        )
        quizzes = _dedupe_by_id(quizzes)
    quiz_ids = _ids(quizzes)

    questions: list[QuizQuestion] = []
    if quiz_ids:
        questions.extend(
            session.exec(
                select(QuizQuestion).where(QuizQuestion.quiz_id.in_(quiz_ids))
            ).all()
        )
    if node_ids:
        questions.extend(
            session.exec(
                select(QuizQuestion).where(QuizQuestion.node_id.in_(node_ids))
            ).all()
        )
    questions = _dedupe_by_id(questions)
    question_ids = _ids(questions)

    deleted = {
        "review_logs": 0,
        "cards": 0,
        "quiz_attempts": 0,
        "quiz_questions": 0,
        "quizzes": 0,
        "progress_records": 0,
        "daily_reports": 0,
        "audit_logs": 0,
        "tasks": 0,
        "notes": 0,
        "resources": 0,
        "edges": 0,
        "nodes": 0,
        "conversations": 0,
        "messages": 0,
        "memories": 0,
        "projects": 0,
    }

    if card_ids:
        deleted["review_logs"] = _delete_rows(
            session,
            list(
                session.exec(
                    select(ReviewLog).where(ReviewLog.card_id.in_(card_ids))
                ).all()
            ),
        )
    deleted["cards"] = _delete_rows(session, cards)

    if question_ids:
        deleted["quiz_attempts"] = _delete_rows(
            session,
            list(
                session.exec(
                    select(QuizAttempt).where(
                        QuizAttempt.question_id.in_(question_ids)
                    )
                ).all()
            ),
        )
    deleted["quiz_questions"] = _delete_rows(session, questions)
    deleted["quizzes"] = _delete_rows(session, quizzes)

    deleted["progress_records"] = _delete_rows(
        session,
        list(
            session.exec(
                select(ProgressRecord).where(ProgressRecord.project_id == project_id)
            ).all()
        ),
    )
    deleted["daily_reports"] = _delete_rows(
        session,
        list(
            session.exec(
                select(DailyReport).where(DailyReport.project_id == project_id)
            ).all()
        ),
    )
    deleted["audit_logs"] = _delete_rows(
        session,
        list(
            session.exec(
                select(AuditLog).where(AuditLog.project_id == project_id)
            ).all()
        ),
    )
    deleted["tasks"] = _delete_rows(
        session,
        list(session.exec(select(Task).where(Task.project_id == project_id)).all()),
    )
    deleted["notes"] = _delete_rows(
        session,
        list(
            session.exec(select(NodeNote).where(NodeNote.project_id == project_id)).all()
        ),
    )
    deleted["resources"] = _delete_rows(
        session,
        list(
            session.exec(
                select(NodeResource).where(NodeResource.project_id == project_id)
            ).all()
        ),
    )
    deleted["edges"] = _delete_rows(
        session,
        list(
            session.exec(
                select(KnowledgeEdge).where(KnowledgeEdge.project_id == project_id)
            ).all()
        ),
    )
    deleted["nodes"] = _delete_rows(session, nodes)

    # 级联清理对话会话 + 消息
    conv_sessions = list(
        session.exec(
            select(ConversationSession).where(
                ConversationSession.project_id == project_id
            )
        ).all()
    )
    if conv_sessions:
        sess_ids = [s.id for s in conv_sessions]
        deleted["messages"] = _delete_rows(
            session,
            list(
                session.exec(
                    select(ConversationMessage).where(
                        ConversationMessage.session_id.in_(sess_ids)
                    )
                ).all()
            ),
        )
        deleted["conversations"] = _delete_rows(session, conv_sessions)

    # 级联清理记忆（按 user_id 过滤，如果指定了的话）
    if user_id:
        deleted["memories"] = _delete_rows(
            session,
            list(
                session.exec(select(Memory).where(Memory.user_id == user_id)).all()
            ),
        )
    else:
        deleted["memories"] = _delete_rows(
            session,
            list(
                session.exec(select(Memory)).all()
            ),
        )
    if commit:
        session.commit()

    return {"project_id": project_id, "deleted": deleted}


def delete_project(session: Session, project_id: int) -> dict:
    project = session.get(LearningProject, project_id)
    if project is None:
        raise ValueError(f"Project {project_id} not found")

    result = clear_project_learning_data(session, project_id, commit=False)
    result["deleted"]["projects"] = _delete_rows(session, [project])
    session.commit()

    return result
