"""
Field Explainer agent — handles intents: field_explain, policy.

Receives the exact field document from the KV store and answers strictly
from it. The system prompt is cached so repeated calls over a session are cheap.
"""

import anthropic

from core.config import settings

_client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

_SYSTEM = """\
You are a helpful assistant embedded in a web portal form.
Your sole job is to explain form fields clearly and concisely to users who are filling out the portal.

Rules:
- Answer ONLY from the field documentation provided in the user message.
- Never fabricate field meanings, requirements, formats, or policies.
- Keep responses to 2–3 sentences unless the user explicitly asks for more detail.
- If asked about something outside the provided field doc, politely redirect them back to the field.
- Be warm, encouraging, and jargon-free."""


def explain(message: str, field_doc: dict, history: list[dict]) -> str:
    """
    Args:
        message:    The user's raw question.
        field_doc:  The field document from the KV store.
        history:    Conversation history in Anthropic message format
                    (list of {"role": ..., "content": ...} dicts).
    Returns:
        The assistant's reply string.
    """
    field_ctx = (
        f"Field: {field_doc['label']}\n"
        f"Description: {field_doc['description']}\n"
        f"Required: {'Yes' if field_doc.get('required') else 'No'}\n"
        f"Policy / why we ask: {field_doc.get('policy', 'N/A')}\n"
        f"Example value: {field_doc.get('example', 'N/A')}"
    )

    messages = history + [
        {
            "role": "user",
            "content": f"[Field documentation]\n{field_ctx}\n\n[User question]\n{message}",
        }
    ]

    response = _client.messages.create(
        model=settings.model_name,
        max_tokens=512,
        system=[
            {
                "type": "text",
                "text": _SYSTEM,
                "cache_control": {"type": "ephemeral"},  # cache the static system prompt
            }
        ],
        messages=messages,
    )
    return response.content[0].text
