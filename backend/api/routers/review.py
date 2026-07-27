"""Review (FSRS Spaced Repetition) API routes.

Exposes FSRS review operations under /api/review/* endpoint,
complementing the more detailed /api/memories/* for lower-level card management.

This follows the migration plan specification:
- GET /review/due - Get cards due for review
- POST /review/card/{card_id}/rate - Rate a reviewed card
"""

from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Literal, Optional
import logging

from backend.deps import get_db
from backend.services import fsns_service, review_service  # review_service kept for backward compat

logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/review",
    tags=["review"],
    responses={404: {"description": "Not found"}},
)


# ============================================================================
# GET /review/due/{project_id} - Get due cards (simplified interface)
# ============================================================================

@router.get("/due/{project_id}", response_model=List[Dict[str, Any]])
async def get_review_due_cards(
    project_id: int,
    limit: int = Body(20, ge=1, le=100),
    db: Session = Depends(get_db),
    user_id: str = "default",
) -> List[Dict[str, Any]]:
    """Get list of cards due for review in this project (simplified wrapper).

    This is a higher-level wrapper around fsns_service.get_due_cards,
    returning just the card data without extra metadata.
    """
    try:
        # Check project ownership
        from ..models.learning_project import LearningProject
        proj = db.get(LearningProject, project_id)
        if not proj or getattr(proj, 'user_id', '') != user_id:
            raise HTTPException(status_code=404, detail="Project not found or no permission")

        cards = fsns_service.get_due_cards(db, user_id=user_id, project_id=project_id, limit=limit)
        return cards
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get due cards: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve cards: {str(e)}")


# ============================================================================
# POST /review/card/{card_id}/rate - Rate a reviewed card
# ============================================================================

@router.post("/card/{card_id}/rate", response_model=Dict[str, Any])
async def rate_review_card(
    card_id: int,
    rating: Literal[1, 2, 3, 4] = Body(..., ge=1, le=4),  # 1=Again, 2=Hard, 3=Good, 4=Easy
    db: Session = Depends(get_db),
    user_id: str = "default",
) -> Dict[str, Any]:
    """Record a review rating for a flashcard (updates FSRS parameters).

    Args:
        card_id: The ID of the card to rate
        rating: FSRS rating (1=Again, 2=Hard, 3=Good, 4=Easy)
        db: Database session
        user_id: User identifier

    Returns:
        Updated card data with new stability, difficulty, and next_review time.
    """
    try:
        # Verify card exists
        from ..models.card import Card as ModelCard
        card_obj = db.get(ModelCard, card_id)
        if not card_obj:
            raise HTTPException(status_code=404, detail=f"Card {card_id} not found")

        # Optional: verify project ownership
        # For now simplified

        # Call the service
        result = fsns_service.review_card(db, card_id, rating, user_id)

        return {
            "success": True,
            "card_id": card_id,
            "rating": rating,
            "stability": result["stability"],
            "difficulty": result["difficulty"],
            "next_review": result["next_review"],
        }
    except HTTPException:
        raise
    except ValueError as e:
        logger.warning(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception(f"Failed to rate card {card_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Rate failed: {str(e)}")


# ============================================================================
# GET /review/stats/{project_id} - Review statistics
# ============================================================================

@router.get("/stats/{project_id}", response_model=Dict[str, Any])
async def get_review_statistics(
    project_id: int,
    db: Session = Depends(get_db),
    user_id: str = "default",
) -> Dict[str, Any]:
    """Get review statistics for a project."""
    try:
        from ..models.learning_project import LearningProject
        proj = db.get(LearningProject, project_id)
        if not proj or getattr(proj, 'user_id', '') != user_id:
            raise HTTPException(status_code=404, detail="Project not found or no permission")

        stats = fsns_service.get_review_stats(db, user_id=user_id, project_id=project_id)

        return {
            "success": True,
            "data": {
                "project_id": project_id,
                "due_count": stats.get("due_count", 0),
                "total_cards": stats.get("total_cards", 0),
                "new_cards": stats.get("new_cards", 0),
                "learning_cards": stats.get("learning_cards", 0),
                "review_cards": stats.get("review_cards", 0),
            },
        }
    except Exception as e:
        logger.exception(f"Failed to get review stats: {e}")
        raise HTTPException(status_code=500, detail=f"Stats retrieval failed: {str(e)}")
