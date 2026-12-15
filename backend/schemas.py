"""HTTP request and response schemas."""
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

Choice = Literal["A", "B", "C", "D"]


class DocumentStatus(BaseModel):
    doc_id: UUID
    status: Literal["processing", "ready", "failed"]
    error: str | None = None


class GenerateRequest(BaseModel):
    doc_id: UUID


class Options(BaseModel):
    A: str
    B: str
    C: str
    D: str


class PublicQuestion(BaseModel):
    question: str
    options: Options


class QuizResponse(BaseModel):
    quiz_id: UUID
    questions: list[PublicQuestion]


class SubmitRequest(BaseModel):
    quiz_id: UUID
    answers: list[Choice]


class QuestionResult(BaseModel):
    selected: Choice
    correct: Choice
    is_correct: bool


class GradeResponse(BaseModel):
    score: int
    total: int
    percentage: float
    results: list[QuestionResult]
