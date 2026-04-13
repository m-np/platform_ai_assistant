from fastapi import APIRouter, Response

from core.logger import log_feedback
from models.schemas import FeedbackRequest

router = APIRouter()


@router.post("/feedback", status_code=204)
def feedback(request: FeedbackRequest) -> Response:
    """
    Thumbs up / thumbs down on an assistant reply.

    message_id ties back to the ChatResponse that generated the reply.
    Entries are appended to logs/feedback.jsonl and form the RLHF signal.
    """
    log_feedback(
        session_id=request.session_id,
        message_id=request.message_id,
        rating=request.rating,
        comment=request.comment,
    )
    return Response(status_code=204)
