from enum import Enum
from typing import Optional

from pydantic import BaseModel


# ---------------------------------------------------------------------------
# Inbound context injected by the frontend on every message
# ---------------------------------------------------------------------------

class FieldContext(BaseModel):
    """
    Structural metadata the UI sends with every chat message.
    The frontend should populate these automatically based on which tab is
    active and which field currently has focus — the user never types this.
    """
    active_tab: Optional[str] = None      # e.g. "tab_1"
    focused_field: Optional[str] = None   # e.g. "occupation"
    field_value: Optional[str] = None     # current value the user has typed


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    session_id: str          # stable ID for the browser session (UUID)
    message: str
    context: FieldContext = FieldContext()


class ChatResponse(BaseModel):
    session_id: str
    message_id: str          # UUID — used to correlate feedback
    reply: str
    intent: str              # field_explain | policy | navigation | validation | off_topic
    source_field_id: Optional[str] = None  # "tab_1:occupation" — for citation/audit


# ---------------------------------------------------------------------------
# Feedback
# ---------------------------------------------------------------------------

class FeedbackRating(str, Enum):
    thumbs_up = "thumbs_up"
    thumbs_down = "thumbs_down"


class FeedbackRequest(BaseModel):
    session_id: str
    message_id: str
    rating: FeedbackRating
    comment: Optional[str] = None
