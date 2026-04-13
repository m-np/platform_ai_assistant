"""
KV store — primary retrieval layer.

Because the context injector already tells us exactly which tab and field the
user is looking at, we don't need vector search. Retrieval is a deterministic
dictionary lookup: tab_id + field_id → field document.
"""

import json
from pathlib import Path
from typing import Optional

_DATA_PATH = Path(__file__).parent / "data" / "fields.json"


class KVStore:
    def __init__(self) -> None:
        with open(_DATA_PATH, encoding="utf-8") as f:
            self._data: dict = json.load(f)

    # ------------------------------------------------------------------
    # Field-level lookup
    # ------------------------------------------------------------------

    def get_field(self, tab_id: str, field_id: str) -> Optional[dict]:
        """Return the field document for a specific tab + field, or None."""
        tab = self._data.get("tabs", {}).get(tab_id)
        if not tab:
            return None
        return tab.get("fields", {}).get(field_id)

    # ------------------------------------------------------------------
    # Tab-level lookup
    # ------------------------------------------------------------------

    def get_tab(self, tab_id: str) -> Optional[dict]:
        """Return the full tab document (label + all fields), or None."""
        return self._data.get("tabs", {}).get(tab_id)

    def get_all_tabs(self) -> dict:
        """Return all tabs — used by the /fields endpoint and navigation agent."""
        return self._data.get("tabs", {})

    # ------------------------------------------------------------------
    # Navigation summary (injected into the navigation agent prompt)
    # ------------------------------------------------------------------

    def navigation_summary(self) -> str:
        """
        One-line-per-tab summary, sorted by tab order, e.g.:
          - Personal Information (tab_1): full_name, date_of_birth, address, occupation
          - Contact Details (tab_2): email, phone, preferred_contact
        """
        lines = []
        tabs = self._data.get("tabs", {})
        for tab_id, tab in sorted(tabs.items(), key=lambda x: x[1].get("order", 99)):
            field_names = list(tab.get("fields", {}).keys())
            lines.append(f"- {tab['label']} ({tab_id}): {', '.join(field_names)}")
        return "\n".join(lines)


# Module-level singleton — imported by agents and routes
kv_store = KVStore()
