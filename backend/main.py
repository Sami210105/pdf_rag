"""FastAPI endpoints for PDF upload, quiz generation, and grading."""
import logging
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from uuid import UUID, uuid4

from fastapi import BackgroundTasks, FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .graph import QuizState, build_quiz_graph
from .ingestion import ingest_pdf
from .quiz_generator import hard_check
from .schemas import (
    Choice,
    DocumentStatus,
    GenerateRequest,
    GradeResponse,
    PublicQuestion,
    QuestionResult,
    QuizResponse,
    SubmitRequest,
)

logger = logging.getLogger(__name__)
MAX_PDF_BYTES = 10 * 1024 * 1024
COPY_BLOCK_BYTES = 64 * 1024

app = FastAPI(title="RAG Quiz API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

documents: dict[UUID, DocumentStatus] = {}
answer_keys: dict[UUID, tuple[Choice, ...]] = {}
_generating: set[UUID] = set()
_generation_lock = Lock()


def ingest_upload(doc_id: UUID, path: Path) -> None:
    try:
        ingest_pdf(path, doc_id=str(doc_id))
    except ValueError as exc:
        documents[doc_id] = DocumentStatus(doc_id=doc_id, status="failed", error=str(exc))
    except Exception as exc:
        logger.error("Ingestion failed for %s (%s)", doc_id, type(exc).__name__)
        documents[doc_id] = DocumentStatus(
            doc_id=doc_id, status="failed", error="The PDF could not be read or indexed."
        )
    else:
        documents[doc_id] = DocumentStatus(doc_id=doc_id, status="ready")
    finally:
        path.unlink(missing_ok=True)


@app.post("/upload", response_model=DocumentStatus, status_code=202)
def upload(file: UploadFile, background_tasks: BackgroundTasks) -> DocumentStatus:
    if file.content_type != "application/pdf":
        raise HTTPException(415, "Choose a PDF file.")
    if file.size is not None and file.size > MAX_PDF_BYTES:
        raise HTTPException(413, "The PDF exceeds the 10 MiB limit.")

    block = file.file.read(COPY_BLOCK_BYTES)
    if not block.startswith(b"%PDF-"):
        raise HTTPException(415, "This file is empty or is not a valid PDF.")

    path = None
    try:
        with NamedTemporaryFile(suffix=".pdf", delete=False) as target:
            path = Path(target.name)
            total = 0
            while block:
                total += len(block)
                if total > MAX_PDF_BYTES:
                    raise HTTPException(413, "The PDF exceeds the 10 MiB limit.")
                target.write(block)
                block = file.file.read(COPY_BLOCK_BYTES)
    except Exception:
        if path is not None:
            path.unlink(missing_ok=True)
        raise

    doc_id = uuid4()
    status = DocumentStatus(doc_id=doc_id, status="processing")
    documents[doc_id] = status
    background_tasks.add_task(ingest_upload, doc_id, path)
    return status


@app.get("/status/{doc_id}", response_model=DocumentStatus)
def get_status(doc_id: UUID) -> DocumentStatus:
    if doc_id not in documents:
        raise HTTPException(404, "Document not found.")
    return documents[doc_id]


@app.post("/generate-quiz", response_model=QuizResponse)
def generate_quiz(request: GenerateRequest) -> QuizResponse:
    if get_status(request.doc_id).status != "ready":
        raise HTTPException(409, "The document is not ready.")
    initial: QuizState = {
        "doc_id": str(request.doc_id),
        "questions": [],
        "feedback": "",
        "valid": False,
        "attempts": 0,
    }
    with _generation_lock:
        if request.doc_id in _generating:
            raise HTTPException(409, "A quiz is already being generated for this PDF.")
        _generating.add(request.doc_id)
    try:
        result = build_quiz_graph().invoke(initial)
    except Exception as exc:
        logger.error("Quiz generation failed for %s (%s)", request.doc_id, type(exc).__name__)
        raise HTTPException(
            502, "The quiz service could not generate a quiz. Try Generate quiz again."
        ) from exc
    finally:
        with _generation_lock:
            _generating.remove(request.doc_id)

    if not result["valid"]:
        raise HTTPException(422, "The quiz did not pass validation after three attempts. Try again or upload a different PDF.")
    questions = result["questions"]
    hard_check(questions)
    quiz_id = uuid4()
    answer_keys[quiz_id] = tuple(item["answer"] for item in questions)
    return QuizResponse(
        quiz_id=quiz_id,
        questions=[
            PublicQuestion(question=item["question"], options=item["options"])
            for item in questions
        ],
    )


@app.post("/submit", response_model=GradeResponse)
def submit(request: SubmitRequest) -> GradeResponse:
    key = answer_keys.get(request.quiz_id)
    if key is None:
        raise HTTPException(404, "Quiz not found.")
    if len(request.answers) != len(key):
        raise HTTPException(422, f"Submit exactly {len(key)} answers in question order.")

    results = [
        QuestionResult(selected=selected, correct=correct, is_correct=selected == correct)
        for selected, correct in zip(request.answers, key)
    ]
    score = sum(result.is_correct for result in results)
    return GradeResponse(
        score=score,
        total=len(key),
        percentage=round(100 * score / len(key), 2),
        results=results,
    )
