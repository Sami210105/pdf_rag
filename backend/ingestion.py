"""Extract, split, and index PDF text and structured page content."""
import logging
import os
from pathlib import Path
from threading import Lock
from uuid import uuid4

import pymupdf
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from .vector_store import add_chunks

logger = logging.getLogger(__name__)
_pdf_lock = Lock()
MAX_OCR_PAGES = 30
MAX_VISION_PAGES = 8


def table_passages(title, headers, rows):
    """Keep each row tied to its column headers, even when retrieved on its own."""
    for row in rows:
        if len(row) != len(headers) or not any(row):
            continue
        cells = [
            f"{header} = {value}" for header, value in zip(headers, row)
            if header and value
        ]
        if cells:
            yield title + "\n" + " | ".join(cells)


def native_tables(page):
    for table in page.find_tables().tables:
        # A guessed header would make the indexed values misleading.
        headers = [" ".join((value or "").split()) for value in table.header.names]
        rows = table.extract()
        if not table.header.external:
            rows = rows[1:]
        rows = [[" ".join((value or "").split()) for value in row] for row in rows]
        if not rows or any(len(row) != len(headers) for row in rows):
            continue
        columns = [
            i for i, header in enumerate(headers)
            if header or any(row[i] for row in rows)
        ]
        headers = [headers[i] for i in columns]
        if not headers or not all(headers) or len(set(headers)) != len(headers):
            continue
        rows = [[row[i] for i in columns] for row in rows]
        passages = list(table_passages("Table", headers, rows))
        if passages:
            yield pymupdf.Rect(table.bbox), passages


def page_documents(pdf, doc_id, reader):
    prose, structured = [], []
    ocr_attempts = vision_attempts = 0
    ocr_available = True
    for page in pdf:
        metadata = {"doc_id": doc_id, "page": page.number + 1}
        blocks = [block for block in page.get_text("blocks") if block[6] == 0 and block[4].strip()]
        tables = list(native_tables(page)) if blocks else []
        for _, rows in tables:
            structured.extend(Document(page_content=row, metadata={**metadata, "kind": "table"}) for row in rows)

        text = "\n\n".join(
            block[4].strip() for block in blocks
            if not any(rect.contains(pymupdf.Rect(block[:4])) for rect, _ in tables)
        )
        has_images = not blocks and bool(page.get_image_info())
        if has_images and ocr_available and ocr_attempts < MAX_OCR_PAGES:
            ocr_attempts += 1
            try:
                ocr_page = page.get_textpage_ocr(dpi=180, full=True)
                text = page.get_text(textpage=ocr_page).strip()
            except (RuntimeError, ValueError, FileNotFoundError) as exc:
                ocr_available = False
                logger.warning("Local PDF OCR unavailable (%s)", type(exc).__name__)

        if text:
            prose.append(Document(page_content=text, metadata={**metadata, "kind": "text"}))

        if reader is None or vision_attempts >= MAX_VISION_PAGES:
            continue
        if not has_images and not page.get_image_info() and len(page.get_drawings()) < 2:
            continue

        from .pdf_visuals import read_visuals

        vision_attempts += 1
        reading = read_visuals(reader, page)
        if reading is None:
            continue
        if not tables:
            for table in reading.tables:
                structured.extend(
                    Document(page_content=row, metadata={**metadata, "kind": "visual_table"})
                    for row in table_passages(table.title.strip() or "Table", table.headers, table.rows)
                )
        for edge in reading.edges:
            if not edge.source.strip() or not edge.target.strip():
                continue
            arrow = f" --[{edge.branch.strip()}]--> " if edge.branch.strip() else " --> "
            structured.append(Document(
                page_content=f"Flowchart: {edge.source.strip()}{arrow}{edge.target.strip()}",
                metadata={**metadata, "kind": "flowchart"},
            ))
    return prose, structured


def ingest_pdf(pdf_path: str | Path, *, doc_id: str | None = None) -> str:
    """Index a readable PDF and return its unique document ID."""
    doc_id = doc_id or str(uuid4())
    reader = None
    if os.getenv("PDF_VISION_ENABLED", "").strip().lower() == "true":
        from .pdf_visuals import visual_reader

        reader = visual_reader()

    # PyMuPDF does not support concurrent use from multiple threads.
    with _pdf_lock, pymupdf.open(Path(pdf_path)) as pdf:
        if not pdf.is_pdf:
            raise ValueError("The file must be a PDF.")
        if pdf.needs_pass:
            raise ValueError("Password-protected PDFs are unsupported.")
        prose, structured = page_documents(pdf, doc_id, reader)

    if not prose and not structured:
        raise ValueError("The PDF has no extractable text. Set up local OCR or upload a PDF with selectable text.")

    splitter = RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=100)
    chunks = splitter.split_documents(prose) + structured
    add_chunks(chunks, ids=[str(uuid4()) for _ in chunks])
    return doc_id
