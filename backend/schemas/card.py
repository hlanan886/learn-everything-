"""Pydantic models for card-related API responses."""

from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class CardResponse(BaseModel):
    """Base card response model."""
    id: int
    node_id: Optional[int]
    project_id: int
    front: str
    back: str
    card_type: str
    stability: float
    difficulty: float
    state: int
    step: int
    reps: int
    last_review: Optional[str]
    next_review: str
    due_order: int
    suspended: bool


class CardListResponse(BaseModel):
    """Response for list of cards."""
    success: bool
    data: List[CardResponse]
    count: int
    project_id: int


class ReviewResultResponse(BaseModel):
    """Response after reviewing a card."""
    success: bool
    card_id: int
    rating: int
    stability: float
    difficulty: float
    next_review: Optional[str]


class CardUpdateResponse(BaseModel):
    """Response for card update operations (suspend/reset)."""
    success: bool
    card_id: int
    suspended: Optional[bool] = None
    reset: Optional[bool] = None


class CardsGeneratedResponse(BaseModel):
    """Response for generated cards from node content."""
    success: bool
    node_id: int
    generated: int
    cards: List[CardResponse]


class CardHistoryResponse(BaseModel):
    """Response with card review history."""
    success: bool
    card_id: int
    history: List[Dict[str, Any]]
    count: int


class ReviewStatsResponse(BaseModel):
    """Review statistics response."""
    success: bool
    data: Dict[str, Any]
