"""Run the two-agent graph against a PDF and print its progress."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .graph import QuizState, build_quiz_graph
from .ingestion import ingest_pdf
from .test_ingestion import write_sample
from .test_quiz_generator import SAMPLE


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, nargs="?")
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        path = args.pdf
        if path is None:
            path = Path(directory) / "solar_system.pdf"
            write_sample(path, SAMPLE)
        doc_id = ingest_pdf(path)

    state: QuizState = {
        "doc_id": doc_id, "questions": [], "feedback": "", "valid": False, "attempts": 0
    }
    graph = build_quiz_graph()
    for mode, event in graph.stream(state, stream_mode=["tasks", "values"]):
        if mode == "values":
            state = event
        elif "input" in event:
            print(f"Running {event['name']}", flush=True)
        elif event["name"] == "validator" and event.get("result"):
            print(f"Validator: {event['result']}", flush=True)

    print(f"Attempts: {state['attempts']} | valid: {state['valid']}")
    print(f"Feedback: {state['feedback']}")
    if not state["valid"]:
        raise SystemExit(1)
    print(json.dumps(state["questions"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
