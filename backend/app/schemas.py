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
