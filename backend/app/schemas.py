"""Shared API contract for the student assistant."""

from pydantic import BaseModel, Field, field_validator, model_validator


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
    title: str = Field(min_length=1, max_length=120)
    content: str = Field(min_length=20, max_length=20000)

    @field_validator("title", "content", mode="before")
    @classmethod
    def trim_synthetic_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class SyntheticDataResponse(BaseModel):
    document_id: str
    source: str
    chunks_indexed: int
    message: str


class StudentRecordRequest(BaseModel):
    student_id: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9-]+$")
    leave_days_available: int = Field(ge=0, le=60)
    classes_attended: int = Field(ge=0, le=10000)
    classes_held: int = Field(gt=0, le=10000)
    attendance_minimum: int = Field(ge=1, le=100)

    @field_validator("student_id", mode="before")
    @classmethod
    def trim_student_id(cls, value):
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def attendance_cannot_exceed_classes_held(self):
        if self.classes_attended > self.classes_held:
            raise ValueError("classes_attended cannot exceed classes_held")
        return self


class StudentRecordResponse(BaseModel):
    student_id: str
    leave_days_available: int
    classes_attended: int
    classes_held: int
    attendance_minimum: int
