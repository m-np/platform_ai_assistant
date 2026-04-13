from fastapi import APIRouter

from agents.orchestrator import route
from models.schemas import ChatRequest, ChatResponse

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    """
    Main chat endpoint.

    The frontend sends a message plus the current UI context
    (active tab, focused field, current field value). The orchestrator
    classifies intent, calls the right specialist agent, and returns
    a grounded reply with a message_id for feedback correlation.
    """
    result = route(
        message=request.message,
        active_tab=request.context.active_tab,
        focused_field=request.context.focused_field,
        field_value=request.context.field_value,
        session_id=request.session_id,
    )
    return ChatResponse(session_id=request.session_id, **result)
