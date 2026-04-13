"""
Navigation Guide agent — handles intent: navigation.

Receives a structured summary of all portal tabs and helps users understand
the tab order, what to prepare, and where to go next.
"""

import anthropic

from core.config import settings

_client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

_SYSTEM = """\
You are a navigation assistant for a multi-tab web portal form.
Your job is to guide users through the portal — explaining tab order, what information to have ready, and what to complete next.

Rules:
- Base all answers strictly on the portal structure provided in the user message.
- Recommend completing tabs in their listed order unless the user has a specific reason to do otherwise.
- Keep responses to 1–3 sentences.
- If the user asks about the meaning of a specific field (not navigation), tell them to click on that field for a detailed explanation.
- Never guess about fields or tabs not present in the provided structure."""


def guide(message: str, nav_summary: str, history: list[dict]) -> str:
    """
    Args:
        message:      The user's navigation question.
        nav_summary:  Output of KVStore.navigation_summary() — one line per tab.
        history:      Conversation history in Anthropic message format.
    Returns:
        The assistant's reply string.
    """
    messages = history + [
        {
            "role": "user",
            "content": f"[Portal structure]\n{nav_summary}\n\n[User question]\n{message}",
        }
    ]

    response = _client.messages.create(
        model=settings.model_name,
        max_tokens=512,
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
