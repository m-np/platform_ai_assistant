from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import chat, feedback, fields

app = FastAPI(
    title="AI Assistant API",
    description="Multi-agent assistant for website portal navigation and field explanation.",
    version="1.0.0",
)

# Allow the React dev server (and any same-origin production host) to call the API.
# Tighten allow_origins to your frontend domain in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router, prefix="/api/v1", tags=["chat"])
app.include_router(feedback.router, prefix="/api/v1", tags=["feedback"])
app.include_router(fields.router, prefix="/api/v1", tags=["fields"])


@app.get("/health", tags=["health"])
def health() -> dict:
    return {"status": "ok"}
