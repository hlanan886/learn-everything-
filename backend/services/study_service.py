"""学习业务服务包装层 - FastAPI 适配层，包装 learning_ext.services.core 业务函数."""

import asyncio
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy.orm import Session
from backend.deps import LocalSession

llm_executor = ThreadPoolExecutor(max_workers=4)


def get_session() -> Session:
    return LocalSession()


class StudyService:

    @staticmethod
    async def get_workbench_state(project_id: int) -> Dict[str, Any]:
        from learning_ext.services.core import load_workbench_state
        db = get_session()
        try:
            state = load_workbench_state(db, project_id=project_id, user_id="default")
            return state
        finally:
            db.close()

    @staticmethod
    async def generate_roadmap(project_id: int, topic: str, background: str = "",
                               goal: str = "", weekly_hours: float = 10.0) -> Dict[str, Any]:
        from learning_ext.services.core import generate_roadmap
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(llm_executor, generate_roadmap,
                                            topic, background, goal, weekly_hours)
        return result

    @staticmethod
    async def get_due_cards(project_id: int) -> List[Dict[str, Any]]:
        from learning_ext.services.core import get_due_cards
        db = get_session()
        try:
            cards = get_due_cards(db, user_id="default", project_id=project_id, limit=100)
            return [{"card_id": c.id, "node_id": c.node_id, "next_review": c.next_review.isoformat()} for c in cards]
        finally:
            db.close()

    @staticmethod
    async def generate_quiz(node_id: int, topic: str = "") -> Dict[str, Any]:
        from learning_ext.quiz.service import generate_quiz
        db = get_session()
        try:
            result = generate_quiz(db, node_id=node_id, topic=topic)
            return result
        finally:
            db.close()

    @staticmethod
    async def get_weak_nodes(project_id: int) -> List[Dict[str, Any]]:
        from learning_ext.quiz.service import get_weak_nodes
        db = get_session()
        try:
            nodes = get_weak_nodes(db, project_id=project_id)
            return [{"node_id": n.id, "name": n.name, "mastery": n.mastery} for n in nodes]
        finally:
            db.close()