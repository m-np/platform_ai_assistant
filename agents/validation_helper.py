"""
Validation Helper agent — handles intent: validation.

Given a field document and the user's current entered value, checks for
obvious format issues and reassures the user if the value looks correct.
"""

import anthropic

from core.config import settings

_client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

_SYSTEM = """\
You are a validation assistant for a web portal form.
Given a field's documentation and the value the user has entered, check whether the value looks correct.

Rules:
- Flag obvious issues: wrong format, clearly invalid data, value that doesn't match the field type.
- Suggest corrections gently and specifically — tell the user exactly what to fix.
- If the value looks valid, reassure the user briefly (1 sentence).
- Never invent validation rules not described in the field documentation.
- Keep responses to 1–2 sentences maximum."""


def validate(message: str, field_doc: dict, field_value: str, history: list[dict]) -> str:
    """
    Args:
        message:      The user's question (e.g. "is this right?").
        field_doc:    The field document from the KV store.
        field_value:  The value the user has currently entered in the field.
        history:      Conversation history in Anthropic message format.
    Returns:
        The assistant's reply string.
    """
    field_ctx = (
        f"Field: {field_doc['label']}\n"
        f"Description: {field_doc['description']}\n"
        f"Type: {field_doc.get('type', 'text')}\n"
        f"Example value: {field_doc.get('example', 'N/A')}\n"
        f"User's entered value: {field_value!r}"
    )

    messages = history + [
        {
            "role": "user",
            "content": f"[Field documentation]\n{field_ctx}\n\n[User question]\n{message}",
        }
    ]

    response = _client.messages.create(
        model=settings.model_name,
        max_tokens=256,
        system=[
            {
                "type": "text",
                "text": _SYSTEM,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=messages,
    )
    return response.content[0].text
