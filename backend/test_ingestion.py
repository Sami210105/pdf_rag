"""Index a sample PDF and verify document-scoped retrieval."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import pymupdf

from .ingestion import ingest_pdf
from .vector_store import retrieve


def write_sample(path: Path, text: str = "") -> None:
    with pymupdf.open() as pdf:
        page = pdf.new_page()
        if text:
            page.insert_text((72, 72), text)
        pdf.save(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, nargs="?")
    parser.add_argument("--query", default="How do solar panels generate electricity?")
    args = parser.parse_args()

    with TemporaryDirectory() as directory:
        root = Path(directory)
        blank = root / "blank.pdf"
        write_sample(blank)
        try:
            ingest_pdf(blank)
        except ValueError as exc:
            assert "no extractable text" in str(exc)
            print(f"PASS blank PDF rejected: {exc}")
        else:
            raise AssertionError("Blank PDF was accepted")

        sample = root / "sample.pdf"
        if args.pdf is None:
            write_sample(sample, "Solar panels convert sunlight into electricity using photovoltaic cells.")
        other = root / "other.pdf"
        write_sample(other, "Basalt forms when lava cools and solidifies.")
        doc_id = ingest_pdf(args.pdf or sample)
        other_id = ingest_pdf(other)

        results = retrieve(args.query, doc_id)
        assert 1 <= len(results) <= 4
        assert all(chunk.metadata["doc_id"] == doc_id for chunk in results)
        other_results = retrieve(args.query, other_id)
        assert other_results and all(chunk.metadata["doc_id"] == other_id for chunk in other_results)
        print("PASS document filter verified with a separate control PDF.")
        print(f"Source: {(args.pdf or sample).name} | {len(results)} retrieved excerpts")
        for chunk in results:
            print(f"Page {chunk.metadata['page']}: {chunk.page_content[:220]}")


if __name__ == "__main__":
    main()
