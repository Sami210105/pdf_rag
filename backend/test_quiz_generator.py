"""Check quiz validation and generate a quiz using an indexed PDF."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .ingestion import ingest_pdf
from .quiz_generator import generate_quiz, hard_check, parse_json
from .test_ingestion import write_sample

SAMPLE = """The solar system has eight planets.
Mercury is the closest planet to the Sun.
Venus is the hottest planet because of its thick atmosphere.
Earth has one natural satellite, the Moon.
Mars appears red because of iron oxide on its surface.
Jupiter is the largest planet in the solar system.
Saturn is known for its prominent rings."""


def check_validation() -> None:
    quiz = [
        {"question": f"Question {i}?", "options": dict(zip("ABCD", ["One", "Two", "Three", "Four"])), "answer": "A"}
        for i in range(5)
    ]
    fence = chr(96) * 3
    assert parse_json(f"{fence}json\n{json.dumps(quiz)}\n{fence}") == quiz
    hard_check(quiz)

    bad_options, bad_answer, duplicate = [deepcopy(quiz) for _ in range(3)]
    bad_options[0]["options"].pop("D")
    bad_answer[0]["answer"] = "E"
    duplicate[1]["question"] = " QUESTION  0 "
    for invalid in (quiz[:4], bad_options, bad_answer, duplicate):
        try:
            hard_check(invalid)
        except ValueError:
            continue
        raise AssertionError("An invalid quiz passed validation.")
    print("PASS JSON fences, question count, options, answer letters, and duplicate detection.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, nargs="?")
    parser.add_argument("--checks-only", action="store_true")
    args = parser.parse_args()

    check_validation()
    if args.checks_only:
        return

    with TemporaryDirectory() as directory:
        path = args.pdf
        if path is None:
            path = Path(directory) / "solar_system.pdf"
            write_sample(path, SAMPLE)
        quiz = generate_quiz(ingest_pdf(path))
    print(json.dumps(quiz, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
