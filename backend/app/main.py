"""FastAPI entry point for the student services assistant."""

from fastapi import FastAPI

from .schemas import ChatRequest, ChatResponse, HealthResponse


app = FastAPI(
    title="University Student Services Assistant",
    description="Hackathon MVP API for policy answers with citations and student service tools.",
    version="0.1.0",
)


@app.get("/api/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    """Report API readiness. Ollama is connected in a later project step."""
    return HealthResponse(
        status="ok",
        ollama_model="not-configured",
        ollama_available=False,
    )


@app.post("/api/chat", response_model=ChatResponse, tags=["assistant"])
def chat(request: ChatRequest) -> ChatResponse:
    """Temporary contract endpoint; RAG and deterministic tools come next."""
    return ChatResponse(
        answer=(
            "The API received your question. Policy search and student-service "
            "rules will be connected in the next steps."
        ),
        route="setup",
        citations=[],
        model="not-configured",
        fallback=True,
    )
