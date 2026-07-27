"""FSRS Review Service - Production Ready.

This service module provides a clean, typed interface for FSRS spaced repetition operations.
All functions accept SQLAlchemy Session as first argument and return pure data.

IMPORTANT: This module correctly imports from learning_ext.fsnsreview (no underscore between fsns and review).
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

from sqlalchemy.orm import Session
from sqlmodel import select

from learning_ext.db.models import Card, ReviewLog, KnowledgeNode

# CORRECT IMPORT: learning_ext.fsrs_review.service (original module)
from learning_ext.fsrs_review.service import (
    RATING_AGAIN,
    RATING_EASY,
    RATING_GOOD,
    RATING_HARD,
    get_due_cards as _get_due_cards_raw,
    get_review_stats as _get_review_stats_raw,
    review_card as _review_card_raw,
    generate_cards_from_node as _generate_cards_from_node_raw,
    _OUR_NEW,
)

logger = logging.getLogger(__name__)


# ============================================================================
# Constants
# ============================================================================

_VALID_RATINGS = (RATING_AGAIN, RATING_EASY, RATING_GOOD, RATING_HARD)
STATE_MAP = {0: 1, 1: 1, 2: 2, 3: 3}  # Our internal state -> FSRS state


# ============================================================================
# Helper Functions
# ============================================================================

def _validate_rating(rating: int) -> None:
    if rating not in _VALID_RATINGS:
        raise ValueError(f"Invalid rating {rating}, must be 1-4 (Again/Hard/Good/Easy)")


def _card_to_dict(card: Card) -> Dict[str, Any]:
    """Convert Card ORM object to dict."""
    return {
        "id": card.id or 0,
        "node_id": card.node_id,
        "project_id": card.project_id,
        "front": card.front or "",
        "back": card.back or "",
        "card_type": card.card_type or "basic",
        "stability": float(card.stability or 0.0),
        "difficulty": float(card.difficulty or 0.0),
        "state": card.state or 0,
        "step": card.step or 0,
        "reps": card.reps or 0,
        "last_review": card.last_review.isoformat() if card.last_review else None,
        "next_review": card.next_review.isoformat() if card.next_review else None,
        "due_order": card.due_order or 0,
        "suspended": bool(card.suspended or False),
    }


# ============================================================================
# Core Operations
# ============================================================================

def review_card(db: Session, card_id: int, rating: int, user_id: str = "default") -> Dict[str, Any]:
    """Review a flashcard and update its FSRS parameters.

    Args:
        db: Database session
        card_id: ID of the card to review
        rating: FSRS rating (1=Again, 2=Hard, 3=Good, 4=Easy)
        user_id: User identifier

    Returns:
        Updated card data as dict

    Raises:
        ValueError: If card doesn't exist or rating invalid
    """
    _validate_rating(rating)
    card = db.get(Card, card_id)
    if card is None:
        raise ValueError(f"Card {card_id} does not exist")

    # Call underlying FSRS engine
    _review_card_raw(db, card_id, rating, user_id)

    # Refresh and return
    db.refresh(card)
    return _card_to_dict(card)


def get_due_cards(
    db: Session,
    user_id: str,
    *,
    project_id: Optional[int] = None,
    limit: int = 100,
) -> List[Dict[str, Any]]:
    """Get cards due for review (sorted by next_review ascending)."""
    now = datetime.utcnow()
    cards = _get_due_cards_raw(
        db, user_id=user_id, project_id=project_id, now=now, limit=limit
    )
    return [_card_to_dict(c) for c in cards]


def get_review_stats(
    db: Session,
    user_id: str,
    *,
    project_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Get review statistics for a user/project."""
    stats = _get_review_stats_raw(db, user_id=user_id, project_id=project_id)
    return {
        "due_count": stats.get("due_count", 0),
        "total_cards": stats.get("total_cards", 0),
        "new_cards": stats.get("new_cards", 0),
        "learning_cards": stats.get("learning_cards", 0),
        "review_cards": stats.get("review_cards", 0),
    }


def generate_cards_from_node(
    db: Session,
    node_id: int,
    user_id: str,
    content: str,
    count: int = 5,
) -> List[Dict[str, Any]]:
    """Generate flashcards from node content using AI."""
    node = db.get(KnowledgeNode, node_id)
    if node is None:
        raise ValueError(f"Node {node_id} does not exist")

    cards = _generate_cards_from_node_raw(
        db, node_id, user_id, content, count=count
    )
    return [_card_to_dict(c) for c in cards]


# ============================================================================
# Batch & Management Operations
# ============================================================================

def reset_card_state(db: Session, card_id: int, user_id: str = "default") -> Dict[str, Any]:
    """Reset a card back to new/learning state (for re-learning)."""
    card = db.get(Card, card_id)
    if card is None:
        raise ValueError(f"Card {card_id} not found")

    card.state = _OUR_NEW
    card.stability = 0.0
    card.difficulty = 0.0
    card.next_review = datetime.utcnow()
    card.reps = 0
    db.commit()
    db.refresh(card)

    return {"card_id": card_id, "reset": True}


def suspend_card(db: Session, card_id: int, suspended: bool) -> Dict[str, Any]:
    """Suspend/resume a card."""
    card = db.get(Card, card_id)
    if card is None:
        raise ValueError(f"Card {card_id} not found")

    card.suspended = suspended
    db.commit()
    db.refresh(card)

    return {"card_id": card_id, "suspended": suspended}


def get_card_history(db: Session, card_id: int, limit: int = 50) -> List[Dict[str, Any]]:
    """Get review history for a card."""
    from learning_ext.db.models import ReviewLog

    logs = db.exec(
        select(ReviewLog)
        .where(ReviewLog.card_id == card_id)
        .order_by(ReviewLog.reviewed_at.desc())
        .limit(limit)
    ).all()

    return [
        {
            "id": log.id,
            "rating": log.rating,
            "state_before": log.state,
            "stability_after": log.stability,
            "difficulty_after": log.difficulty,
            "reviewed_at": log.reviewed_at.isoformat(),
        }
        for log in logs
    ]


def generate_all_cards_for_project(
    db: Session,
    project_id: int,
    user_id: str,
    count: int = 5,
) -> Dict[str, Any]:
    """Generate cards for all nodes in a project."""
    from learning_ext.db.models import KnowledgeNode

    nodes = db.exec(
        select(KnowledgeNode).where(KnowledgeNode.project_id == project_id)
    ).all()

    generated: List[Dict[str, Any]] = []
    skipped = 0
    errors = []

    for node in nodes:
        content = node.description or ""
        if not content.strip():
            skipped += 1
            continue
        try:
            cards = generate_cards_from_node(
                db, node.id, user_id, content, count=count
            )
            generated.extend(cards)
        except Exception as e:
            errors.append({"node_id": node.id, "error": str(e)})

    return {
        "project_id": project_id,
        "total_nodes": len(nodes),
        "generated": len(generated),
        "skipped": skipped,
        "errors": errors,
    }
