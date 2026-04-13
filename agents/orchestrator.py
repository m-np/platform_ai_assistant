"""
Orchestrator — intent classifier + router + in-memory session store.

Flow for every incoming message:
  1. get_or_create_session(session_id)
  2. classify_intent(message, context)  →  fast haiku call, returns one label
  3. route to the correct specialist agent based on intent + available context
  4. append user/assistant turn to session history (capped at max_history_turns)
  5. return reply + metadata dict consumed by the /chat route
"""

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

import anthropic

from agents.field_explainer import explain
from agents.navigation_guide import guide
from agents.validation_helper import validate
from core.config import settings
from core.logger import logger
from knowledge.kv_store import kv_store

_client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

# ---------------------------------------------------------------------------
# Intent classification
# ---------------------------------------------------------------------------

_INTENT_SYSTEM = """\
Classify the user's question into exactly one intent category.
Respond with JSON only — no prose, no markdown: {"intent": "<category>"}

Categories:
- field_explain  : user wants to know what a field means or how to fill it
- policy         : user asks why a field is required or what their data is used for
- navigation     : user asks about tab order, what to complete next, or how to move around
- validation     : user wants to verify whether their entered value is correct/valid
- off_topic      : question is unrelated to this portal or its fields"""

_INTENT_LABELS = {"field_explain", "policy", "navigation", "validation", "off_topic"}


def _classify_intent(
    message: str,
    active_tab: Optional[str],
    focused_field: Optional[str],
) -> str:
    hint = ""
    if focused_field:
        hint = f" (user is currently focused on field '{focused_field}' in tab '{active_tab}')"

    try:
        response = _client.messages.create(
            model=settings.intent_model_name,
            max_tokens=32,
            system=_INTENT_SYSTEM,
            messages=[{"role": "user", "content": f"Question{hint}: {message}"}],
        )
        intent = json.loads(response.content[0].text).get("intent", "field_explain")
        return intent if intent in _INTENT_LABELS else "field_explain"
    except Exception as exc:
        logger.warning("intent classification failed (%s) — defaulting to field_explain", exc)
        return "field_explain"


# ---------------------------------------------------------------------------
# Session memory
# ---------------------------------------------------------------------------

@dataclass
class Session:
    session_id: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_active: datetime = field(default_factory=datetime.utcnow)
    # Conversation history in Anthropic wire format: [{"role": ..., "content": ...}]
    conversation_history: list[dict] = field(default_factory=list)


_sessions: dict[str, Session] = {}


def get_or_create_session(session_id: str) -> Session:
    if session_id not in _sessions:
        _sessions[session_id] = Session(session_id=session_id)
        logger.info("new session: %s", session_id)
    session = _sessions[session_id]
    session.last_active = datetime.utcnow()
    return session


def _trim_history(session: Session) -> list[dict]:
    """Return the last N turns (2 messages per turn) from session history."""
    max_msgs = settings.max_history_turns * 2
    return session.conversation_history[-max_msgs:]


# ---------------------------------------------------------------------------
# Off-topic fallback
# ---------------------------------------------------------------------------

_OFF_TOPIC = (
    "I'm here to help you navigate this portal and understand its fields. "
    "Could you ask me about a specific field or tab you're working on?"
)


# ---------------------------------------------------------------------------
# Main routing entry point
# ---------------------------------------------------------------------------

def route(
    message: str,
    active_tab: Optional[str],
    focused_field: Optional[str],
    field_value: Optional[str],
    session_id: str,
) -> dict:
    """
    Classify intent, call the right specialist, update session history.

    Returns a dict with keys: reply, intent, source_field_id, message_id.
    """
    session = get_or_create_session(session_id)
    history = _trim_history(session)

    intent = _classify_intent(message, active_tab, focused_field)
    logger.info("session=%s intent=%s tab=%s field=%s", session_id, intent, active_tab, focused_field)

    # Deterministic KV lookup — O(1), no vector search needed
    field_doc = None
    if active_tab and focused_field:
        field_doc = kv_store.get_field(active_tab, focused_field)

    source_field_id = f"{active_tab}:{focused_field}" if (active_tab and focused_field) else None

    # ------------------------------------------------------------------
    # Route to specialist
    # ------------------------------------------------------------------
    if intent == "off_topic":
        reply = _OFF_TOPIC

    elif intent == "navigation":
        reply = guide(message, kv_store.navigation_summary(), history)

    elif intent == "validation":
        if field_doc and field_value:
            reply = validate(message, field_doc, field_value, history)
        elif field_doc:
            # User asked to validate but hasn't entered a value yet
            reply = explain(message, field_doc, history)
        else:
            reply = guide(message, kv_store.navigation_summary(), history)

    else:
        # field_explain or policy — both go to the field explainer
        if field_doc:
            reply = explain(message, field_doc, history)
        elif active_tab:
            # Focused on a tab but not a specific field — give tab overview
            tab = kv_store.get_tab(active_tab)
            if tab:
                tab_summary = (
                    f"Tab: {tab['label']}\n"
                    f"Fields in this tab: {', '.join(tab.get('fields', {}).keys())}"
                )
                reply = guide(message, tab_summary, history)
            else:
                reply = _OFF_TOPIC
        else:
            # No context at all — fall back to navigation
            reply = guide(message, kv_store.navigation_summary(), history)

    # ------------------------------------------------------------------
    # Update session history
    # ------------------------------------------------------------------
    session.conversation_history.append({"role": "user", "content": message})
    session.conversation_history.append({"role": "assistant", "content": reply})

    # Cap stored history
    max_msgs = settings.max_history_turns * 2
    if len(session.conversation_history) > max_msgs:
        session.conversation_history = session.conversation_history[-max_msgs:]

    return {
        "reply": reply,
        "intent": intent,
        "source_field_id": source_field_id,
        "message_id": str(uuid.uuid4()),
    }
