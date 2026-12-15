"""Local vector storage and document-scoped similarity search."""
import atexit
import os
from threading import Lock

from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient, models

COLLECTION = "pdf_chunks"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_SIZE = 384
_store: QdrantVectorStore | None = None
_store_lock = Lock()
_operation_lock = Lock()


def get_vector_store() -> QdrantVectorStore:
    """Reuse one client per process so Qdrant can hold its local storage lock."""
    global _store
    with _store_lock:
        if _store is None:
            embeddings = HuggingFaceEmbeddings(
                model_name=EMBEDDING_MODEL,
                model_kwargs={"device": "cpu"},
                encode_kwargs={"normalize_embeddings": True},
            )
            client = QdrantClient(
                path=os.getenv("QDRANT_DATA_PATH", "./qdrant_data"),
                force_disable_check_same_thread=True,
            )
            try:
                if not client.collection_exists(COLLECTION):
                    client.create_collection(
                        collection_name=COLLECTION,
                        vectors_config=models.VectorParams(
                            size=EMBEDDING_SIZE, distance=models.Distance.COSINE
                        ),
                    )
                _store = QdrantVectorStore(
                    client=client, collection_name=COLLECTION, embedding=embeddings
                )
            except Exception:
                client.close()
                raise
            atexit.register(close_vector_store)
        return _store


def close_vector_store() -> None:
    """Release the local database before removing an evaluation directory."""
    global _store
    with _operation_lock, _store_lock:
        if _store is not None:
            _store.client.close()
            _store = None


def add_chunks(chunks: list[Document], ids: list[str]) -> None:
    """Serialize writes and searches across API worker threads."""
    with _operation_lock:
        get_vector_store().add_documents(chunks, ids=ids)


def retrieve(query: str, doc_id: str, k: int = 4) -> list[Document]:
    """Return up to k chunks from the requested document."""
    query = query.strip()
    if not query or not doc_id.strip() or k < 1:
        raise ValueError("Provide a query, a document ID, and a positive k.")
    doc_filter = models.Filter(
        must=[
            models.FieldCondition(
                key="metadata.doc_id", match=models.MatchValue(value=doc_id)
            )
        ]
    )
    with _operation_lock:
        return get_vector_store().similarity_search(query, k=k, filter=doc_filter)
