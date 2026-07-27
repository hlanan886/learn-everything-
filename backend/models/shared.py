"""共享类型定义 — 用于前后端一致性."""

from pydantic import BaseModel
from typing import Optional, List, Dict, Any


# ===== Project Types =====
class LearningProject(BaseModel):
    id: int
    user_id: str
    title: str
    topic: str
    background: str
    goal: str
    weekly_hours: float
    status: str = "active"
    created_at: str

    class Config:
        orm_mode = True


class ProjectsResponse(BaseModel):
    projects: List[LearningProject]


class ProjectDetail(BaseModel):
    id: int
    user_id: str
    title: str
    topic: str
    background: str
    goal: str
    weekly_hours: float
    status: str
    roadmap_json: str
    created_at: str
    progress: Dict[str, Any]


# ===== Card Types (FSRS) =====
class Card(BaseModel):
    id: int
    node_id: Optional[int]
    project_id: int
    front: str
    back: str
    card_type: str = "basic"
    stability: float = 0.0
    difficulty: float = 0.0
    state: int = 0
    step: int = 0
    reps: int = 0
    last_review: Optional[str]
    next_review: str
    due_order: int = 0
    suspended: bool = False

    class Config:
        orm_mode = True


class CardListResponse(BaseModel):
    success: bool
    data: List[Card]
    count: int
    project_id: int


class ReviewResult(BaseModel):
    success: bool
    card_id: int
    rating: int
    stability: float
    difficulty: float
    next_review: Optional[str]


class ReviewStats(BaseModel):
    due_count: int
    total_cards: int
    new_cards: int
    learning_cards: int
    review_cards: int
    estimated_minutes: float
