import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from core.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)

logger = logging.getLogger("ai_assistant")


def _feedback_path() -> Path:
    """Lazily create log dir and return path to feedback log file."""
    log_dir = Path(settings.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir / "feedback.jsonl"


def log_feedback(
    session_id: str,
    message_id: str,
    rating: str,
    comment: Optional[str],
) -> None:
    entry = {
        "ts": datetime.utcnow().isoformat(),
        "session_id": session_id,
        "message_id": message_id,
        "rating": rating,
        "comment": comment,
    }
    with open(_feedback_path(), "a") as f:
        f.write(json.dumps(entry) + "\n")
    logger.info("feedback logged: message_id=%s rating=%s", message_id, rating)
