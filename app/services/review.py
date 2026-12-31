from sqlalchemy import select

from app.db.models import Image, Post, Review, Suggestion


class Conflict(Exception):
    pass


def describe(db, suggestion: Suggestion) -> dict:
    review = db.scalar(select(Review).where(Review.suggestion_id == suggestion.id))
    return {
        "suggestion_id": suggestion.id,
        "post": db.get(Post, suggestion.post_id).title,
        "image": db.get(Image, suggestion.image_id).path,
        "score": suggestion.score,
        "guard_accepted": suggestion.accepted,
        "reasons": suggestion.reasons,
        "review": {"decision": review.decision, "note": review.note} if review else None,
    }


def decide(db, suggestion: Suggestion, decision: str, note: str | None) -> dict:
    review = db.scalar(select(Review).where(Review.suggestion_id == suggestion.id))
    if review and review.decision != decision:
        raise Conflict(f"Already {review.decision}")
    if not review:  # repeating the same decision changes nothing
        if decision == "approved" and not suggestion.accepted:
            raise Conflict("The guard refused this pairing, so it cannot be approved")
        db.add(Review(suggestion_id=suggestion.id, decision=decision, note=note))
        db.commit()
    return describe(db, suggestion)
