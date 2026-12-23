"""Shared API contract for the student assistant."""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=2000)
    student_id: str = Field(default="STU-001", min_length=1, max_length=40)


class Citation(BaseModel):
    id: str
    title: str
    source: str
    snippet: str


class ChatResponse(BaseModel):
    answer: str
    route: str
    citations: list[Citation]
    model: str
    fallback: bool = False


class HealthResponse(BaseModel):
    status: str
    ollama_model: str
    ollama_available: bool


class IngestResponse(BaseModel):
    filename: str
    chunks_indexed: int
    message: str


class EvaluationResult(BaseModel):
    question: str
    expected_source: str
    retrieved_sources: list[str]
    top1_match: bool
    top_k_match: bool


class EvaluationResponse(BaseModel):
    total_questions: int
    top_k: int
    top1_hits: int
    top1_accuracy: float
    top_k_hits: int
    recall_at_k: float
    results: list[EvaluationResult]


class SyntheticDataRequest(BaseModel):
    document_id: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    title: str = Field(min_length=1, max_length=120, strip_whitespace=True)
    content: str = Field(min_length=20, max_length=20000, strip_whitespace=True)


class SyntheticDataResponse(BaseModel):
    document_id: str
    source: str
    chunks_indexed: int
    message: str
