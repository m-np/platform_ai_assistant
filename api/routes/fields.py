from fastapi import APIRouter, HTTPException

from knowledge.kv_store import kv_store

router = APIRouter()


@router.get("/fields")
def get_all_fields() -> dict:
    """Return the full tab/field structure — used by the frontend to build context."""
    return kv_store.get_all_tabs()


@router.get("/fields/{tab_id}")
def get_tab(tab_id: str) -> dict:
    """Return a single tab's fields."""
    tab = kv_store.get_tab(tab_id)
    if not tab:
        raise HTTPException(status_code=404, detail=f"Tab '{tab_id}' not found.")
    return tab


@router.get("/fields/{tab_id}/{field_id}")
def get_field(tab_id: str, field_id: str) -> dict:
    """Return a single field document."""
    field_doc = kv_store.get_field(tab_id, field_id)
    if not field_doc:
        raise HTTPException(
            status_code=404,
            detail=f"Field '{field_id}' not found in tab '{tab_id}'.",
        )
    return field_doc
