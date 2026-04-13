# AI Assistant — Portal Navigation & Field Explanation

A multi-agent AI backend that helps users navigate a multi-tab web portal, understand form fields, and validate their inputs. Built with FastAPI and the Anthropic SDK.

---

## Architecture

```
Browser (React)
  │  POST /api/v1/chat  { session_id, message, context: { active_tab, focused_field, field_value } }
  ▼
FastAPI  (main.py)
  │
  ▼
Orchestrator  (agents/orchestrator.py)
  ├── Intent classifier  →  claude-haiku  →  field_explain | policy | navigation | validation | off_topic
  ├── Session memory     →  in-memory dict, last 10 turns per session
  │
  ├── field_explain / policy  →  Field Explainer agent  →  KV lookup  →  claude-sonnet
  ├── navigation              →  Navigation Guide agent →  tab summary →  claude-sonnet
  ├── validation              →  Validation Helper agent→  KV lookup  →  claude-sonnet
  └── off_topic               →  static refusal message (no LLM call)
  │
  ▼
ChatResponse  { reply, intent, source_field_id, message_id }
```

**Why no RAG?** The context injector already tells the backend exactly which tab and field the user is looking at. Retrieval is a deterministic dictionary lookup (`tab_id + field_id → field doc`) — no vector index needed for a dataset of this size.

---

## Project Structure

```
ai_assistant/
├── main.py                    # FastAPI app, CORS, router registration
├── requirements.txt
├── .env.example
├── core/
│   ├── config.py              # Settings via pydantic-settings (.env)
│   └── logger.py              # Structured logging + feedback JSONL writer
├── models/
│   └── schemas.py             # Pydantic request/response models
├── knowledge/
│   ├── kv_store.py            # tab_id + field_id → field document lookup
│   └── data/fields.json       # Field dataset (replace with your real data)
├── agents/
│   ├── orchestrator.py        # Intent classifier, router, session store
│   ├── field_explainer.py     # Explains field meaning and policy
│   ├── navigation_guide.py    # Guides users across tabs
│   └── validation_helper.py   # Checks entered values
└── api/routes/
    ├── chat.py                # POST /api/v1/chat
    ├── feedback.py            # POST /api/v1/feedback
    └── fields.py              # GET  /api/v1/fields[/{tab_id}[/{field_id}]]
```

---

## Setup

### 1. Install dependencies

```bash
cd ai_assistant
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY
```

### 3. Add your field data

Edit `knowledge/data/fields.json`. The schema is:

```json
{
  "tabs": {
    "tab_1": {
      "label": "Human-readable tab name",
      "order": 1,
      "fields": {
        "field_id": {
          "label": "Field display name",
          "description": "What this field is and how to fill it in.",
          "required": true,
          "type": "text | email | date | phone | select",
          "policy": "Why we collect this / how it is used.",
          "example": "An example value"
        }
      }
    }
  }
}
```

`tab_id` and `field_id` must match the identifiers your React frontend sends in the `context` payload.

### 4. Run

```bash
uvicorn main:app --reload
# API docs: http://localhost:8000/docs
```

---

## API Reference

### `POST /api/v1/chat`

```json
// Request
{
  "session_id": "uuid-string",
  "message": "What does this field mean?",
  "context": {
    "active_tab": "tab_1",
    "focused_field": "occupation",
    "field_value": "Engineeer"
  }
}

// Response
{
  "session_id": "uuid-string",
  "message_id": "uuid-string",
  "reply": "The Occupation field is asking for your current job title...",
  "intent": "field_explain",
  "source_field_id": "tab_1:occupation"
}
```

`context` fields are all optional — the assistant degrades gracefully when context is missing.

---

### `POST /api/v1/feedback`

```json
{
  "session_id": "uuid-string",
  "message_id": "uuid-string",
  "rating": "thumbs_up",
  "comment": "Very clear, thanks!"
}
```

Returns `204 No Content`. Entries are appended to `logs/feedback.jsonl`.

---

### `GET /api/v1/fields`

Returns the full tab/field structure. Useful for the frontend to build the context injector mapping.

Also available:
- `GET /api/v1/fields/{tab_id}` — single tab
- `GET /api/v1/fields/{tab_id}/{field_id}` — single field

---

## Frontend Integration

The key integration point is a small context injector in the React app that wraps every outgoing chat message with the current UI state:

```js
// Minimal example — adapt to your state management
function buildChatPayload(message) {
  return {
    session_id: getOrCreateSessionId(),   // store in sessionStorage
    message,
    context: {
      active_tab: getCurrentTabId(),      // e.g. "tab_1"
      focused_field: getFocusedFieldId(), // e.g. "occupation"
      field_value: getFocusedFieldValue() // current input value, may be null
    }
  };
}
```

Listen to `focus` events on form inputs and tab-change events to keep `active_tab` and `focused_field` up to date. The user should never have to describe where they are — the assistant already knows.

---

## Configuration

All settings are in `.env` (see `.env.example`):

| Variable | Default | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | — | **Required.** Your Anthropic API key. |
| `MODEL_NAME` | `claude-sonnet-4-6` | Model used by specialist agents. |
| `INTENT_MODEL_NAME` | `claude-haiku-4-5-20251001` | Cheaper model used only for intent classification. |
| `MAX_HISTORY_TURNS` | `10` | Back-and-forth turns kept in session memory. |
| `LOG_DIR` | `logs` | Directory for `feedback.jsonl`. |

---

## Roadmap

### Phase 2 — Robustness (next sprint)

- [ ] **Golden eval set** — Write 50 representative queries (field explain, navigation, validation, off-topic, adversarial). Run them against the API and capture pass/fail. Gate all future changes on this suite before merging.
- [ ] **Guardrails hardening** — Red-team the system prompt against prompt injection, jailbreaks, and PII leakage. Add an output filter that strips any content that looks like a system prompt echo.
- [ ] **Error handling** — Return structured `4xx`/`5xx` JSON errors instead of FastAPI defaults. Handle Anthropic rate limits and timeouts gracefully with a user-friendly fallback message.
- [ ] **Input validation** — Reject messages over a character limit. Sanitize `session_id` to prevent log injection.

### Phase 3 — Persistence & Scale

- [ ] **Redis session store** — Replace the in-memory `_sessions` dict with Redis. Set a TTL (e.g. 30 min inactivity) so sessions expire automatically. Enables horizontal scaling and survives server restarts.
- [ ] **Postgres feedback store** — Move `feedback.jsonl` to a Postgres table with columns: `ts`, `session_id`, `message_id`, `rating`, `comment`, `intent`, `source_field_id`. Enables SQL-based quality analysis.
- [ ] **Async FastAPI + async Anthropic client** — Switch all route handlers and agent calls to `async def` + `await` for proper concurrency under load.

### Phase 4 — Intelligence

- [ ] **Proactive assistance** — Add a `POST /api/v1/hint` endpoint the frontend polls after a configurable dwell time (e.g. user pauses on a field for 5 seconds). Returns a short unprompted tip without the user needing to ask.
- [ ] **Graph-aware navigation** — Model field dependencies in `fields.json` (e.g. `id_number` depends on `id_type`). When a user changes an upstream field, the assistant proactively flags downstream fields that may need updating.
- [ ] **Semantic fallback (RAG)** — Add a vector store fallback for open-ended queries that don't map to a specific tab/field (e.g. "which section handles payment information?"). Use the KV path as primary and semantic search only when KV returns nothing.

### Phase 5 — Learning Loop

- [ ] **Feedback dashboard** — Build a simple read endpoint (`GET /api/v1/admin/feedback`) that aggregates thumbs-down by `source_field_id` and `intent`. This surfaces which field descriptions are confusing and need rewriting.
- [ ] **Preference-tuned explainer** — Once ~500 thumbs-up/down pairs are collected, fine-tune a small model on the preference data using GRPO/DPO. Frame it as preference-aligned field explanation — a natural extension of existing CSQ/GRPO work in this repo.
- [ ] **Dataset versioning** — Version `fields.json` (e.g. `fields_v2.json`) and store the active version in each feedback log entry. This makes it possible to attribute quality changes to dataset edits vs. model changes.
