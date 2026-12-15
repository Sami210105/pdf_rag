"""Extract, split, and index PDF text."""
from pathlib import Path
from threading import Lock
from uuid import uuid4

import pymupdf
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from .vector_store import add_chunks

_pdf_lock = Lock()


def ingest_pdf(pdf_path: str | Path, *, doc_id: str | None = None) -> str:
    """Index a readable PDF and return its unique document ID."""
    path = Path(pdf_path)
    if doc_id is None:
        doc_id = str(uuid4())
    pages = []
    with _pdf_lock, pymupdf.open(path) as pdf:
        if not pdf.is_pdf:
            raise ValueError("The file must be a PDF.")
        if pdf.needs_pass:
            raise ValueError("Password-protected PDFs are unsupported.")
        for page in pdf:
            # Preserve PDF text blocks instead of merging lines across columns.
            blocks = page.get_text("blocks")
            text = "\n\n".join(block[4].strip() for block in blocks if block[6] == 0)
            text = text.strip()
            if text:
                pages.append(
                    Document(
                        page_content=text,
                        metadata={"doc_id": doc_id, "page": page.number + 1},
                    )
                )

    if not pages:
        raise ValueError("The PDF has no extractable text. Run OCR on scanned PDFs first.")

    splitter = RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=100)
    chunks = splitter.split_documents(pages)
    add_chunks(chunks, ids=[str(uuid4()) for _ in chunks])
    return doc_id
