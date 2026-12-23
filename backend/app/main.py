"""FastAPI entry point for the student services assistant."""

import logging
import os

import requests
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .evaluation import run_retrieval_evaluation
from .database import add_student_profile, record_interaction
from .ingestion import MAX_UPLOAD_BYTES, ingest_policy_document
from .rag import policy_retriever
from .schemas import (
    ChatRequest,
    ChatResponse,
    EvaluationResponse,
    HealthResponse,
    IngestResponse,
    StudentRecordRequest,
    StudentRecordResponse,
    SyntheticDataRequest,
    SyntheticDataResponse,
)
from .workflow import answer_question


app = FastAPI(
    title="University Student Services Assistant",
    description="Hackathon MVP API for policy answers with citations and student service tools.",
    version="0.1.0",
)
logger = logging.getLogger(__name__)

origins = [
    origin.strip()
    for origin in os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/api/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    """Report API readiness and whether the configured Ollama server responds."""
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    model_name = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
    ollama_available = False
    try:
        ollama_available = requests.get(f"{base_url}/api/tags", timeout=2).ok
    except requests.RequestException:
        pass
    return HealthResponse(
        status="ok",
        ollama_model=model_name,
        ollama_available=ollama_available,
    )


@app.post("/api/chat", response_model=ChatResponse, tags=["assistant"])
def chat(request: ChatRequest) -> ChatResponse:
    """Run one question through the deterministic tools and policy workflow."""
    try:
        result = answer_question(request.message, request.student_id)
        record_interaction(
            student_id=request.student_id,
            question=request.message,
            route=result.get("route", "unknown"),
            answer=result.get("answer", ""),
            citations=result.get("citations", []),
        )
        return ChatResponse(**result)
    except Exception as exc:
        logger.exception("Assistant workflow failed")
        raise HTTPException(
            status_code=503,
            detail="Assistant is temporarily unavailable. Check the RAG model and service configuration.",
        ) from exc


@app.post("/api/ingest", response_model=IngestResponse, tags=["policies"])
async def ingest(file: UploadFile = File(...)) -> IngestResponse:
    """Index a supported policy upload for future cited answers."""
    try:
        payload = await file.read(MAX_UPLOAD_BYTES + 1)
        result = ingest_policy_document(file.filename or "policy.txt", payload)
        return IngestResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Policy ingestion failed")
        raise HTTPException(
            status_code=503,
            detail="Could not index the policy document. Check the embedding model and Chroma storage.",
        ) from exc
    finally:
        await file.close()


@app.post("/api/synthetic-data", response_model=SyntheticDataResponse, tags=["policies"])
def add_synthetic_data(request: SyntheticDataRequest) -> SyntheticDataResponse:
    """Embed and store one synthetic text record in the persistent Chroma index."""
    source = f"synthetic_{request.document_id}.md"
    try:
        chunks_indexed = policy_retriever.add_document(
            source=source,
            title=request.title,
            text=request.content,
        )
    except Exception as exc:
        logger.exception("Synthetic data indexing failed")
        raise HTTPException(
            status_code=503,
            detail="Could not index synthetic data. Check the embedding model and Chroma storage.",
        ) from exc
    return SyntheticDataResponse(
        document_id=request.document_id,
        source=source,
        chunks_indexed=chunks_indexed,
        message="Synthetic document indexed; reusing its ID replaces its previous chunks.",
    )


@app.post("/api/students", response_model=StudentRecordResponse, status_code=201, tags=["students"])
def create_student_record(request: StudentRecordRequest) -> StudentRecordResponse:
    """Create a synthetic student profile for deterministic service tools."""
    try:
        profile = add_student_profile(request.model_dump())
        return StudentRecordResponse(**profile)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Student profile creation failed")
        raise HTTPException(
            status_code=503,
            detail="Could not save the student profile to SQLite.",
        ) from exc


@app.post("/api/evaluation/run", response_model=EvaluationResponse, tags=["evaluation"])
def evaluate_retrieval() -> EvaluationResponse:
    """Run the bundled 20-question source retrieval evaluation."""
    try:
        return EvaluationResponse(**run_retrieval_evaluation())
    except Exception as exc:
        logger.exception("Retrieval evaluation failed")
        raise HTTPException(
            status_code=503,
            detail="Evaluation is temporarily unavailable. Check the RAG dependencies and index.",
        ) from exc
