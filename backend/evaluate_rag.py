"""Score the rank of PDF excerpts using reference-based RAGAS Context Precision."""
import argparse
import asyncio
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from ragas import SingleTurnSample
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import LLMContextPrecisionWithReference
from ragas.run_config import RunConfig

from .config import PROVIDER_ORDER, api_key
from .ingestion import ingest_pdf
from .llm import get_provider
from .vector_store import close_vector_store, retrieve


async def score_precision(question: str, reference: str, contexts: list[str]) -> tuple[float, str]:
    """Judge the retrieved ranking using the configured provider order."""
    sample = SingleTurnSample(user_input=question, reference=reference, retrieved_contexts=contexts)
    errors = []
    for name in PROVIDER_ORDER:
        if not api_key(name):
            continue
        try:
            judge = LangchainLLMWrapper(
                get_provider(name), run_config=RunConfig(timeout=60, max_retries=1)
            )
            metric = LLMContextPrecisionWithReference(llm=judge)
            score = await metric.single_turn_ascore(sample, timeout=90)
            if not math.isfinite(score) or not 0 <= score <= 1:
                raise ValueError("Invalid RAGAS score.")
            return score, name
        except Exception as exc:
            errors.append(f"{name}: {type(exc).__name__}")
    reason = ", ".join(errors) or "No API keys configured"
    raise RuntimeError(f"RAGAS could not score the retrieval ({reason}).")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--question", required=True)
    parser.add_argument("--reference", required=True, help="Verified answer from the PDF.")
    parser.add_argument("--k", type=int, default=4)
    args = parser.parse_args()
    question, reference = args.question.strip(), args.reference.strip()
    if not question or not reference or args.k < 1:
        parser.error("Provide a question, a reference answer, and positive k.")

    with TemporaryDirectory(prefix="ragas-quiz-") as directory:
        previous_path = os.environ.get("QDRANT_DATA_PATH")
        os.environ["QDRANT_DATA_PATH"] = directory
        try:
            doc_id = ingest_pdf(args.pdf)
            chunks = retrieve(question, doc_id, args.k)
        finally:
            close_vector_store()
            if previous_path is None:
                os.environ.pop("QDRANT_DATA_PATH", None)
            else:
                os.environ["QDRANT_DATA_PATH"] = previous_path
    if not chunks:
        parser.exit(1, "No excerpts were retrieved.\n")
    try:
        score, provider = asyncio.run(score_precision(
            question, reference, [chunk.page_content for chunk in chunks]
        ))
    except RuntimeError as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Context Precision@{args.k}: {score:.3f} | judge: {provider}")
    for rank, chunk in enumerate(chunks, start=1):
        excerpt = " ".join(chunk.page_content.split())[:170]
        print(f"{rank}. Page {chunk.metadata['page']} - {excerpt}")


if __name__ == "__main__":
    main()
