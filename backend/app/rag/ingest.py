import logging
from pathlib import Path

from sqlalchemy import delete, select

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.llm.factory import get_llm
from app.models import Chunk, Document, DocumentStatus
from app.rag.chunker import split_text
from app.rag.loader import extract_text
from app.rag.retriever import to_bytes

logger = logging.getLogger(__name__)


def ingest_document(document_id: str) -> None:
    """Extract, chunk and embed one document; runs as a background task with its own session."""
    settings = get_settings()
    with SessionLocal() as db:
        document = db.get(Document, document_id)
        if document is None:
            return
        document.status = DocumentStatus.PROCESSING
        document.error = None
        db.commit()
        try:
            llm = get_llm()
            text = extract_text(Path(document.storage_path))
            pieces = split_text(text, settings.chunk_size, settings.chunk_overlap)
            if not pieces:
                raise ValueError("No readable text was found in this file")
            vectors = llm.embed(pieces)

            db.execute(delete(Chunk).where(Chunk.document_id == document.id))
            db.add_all(
                Chunk(
                    document_id=document.id,
                    knowledge_base_id=document.knowledge_base_id,
                    chunk_index=index,
                    content=piece,
                    embedding=to_bytes(vector),
                )
                for index, (piece, vector) in enumerate(zip(pieces, vectors))
            )
            document.chunk_count = len(pieces)
            document.embedding_model = llm.embedding_model
            document.status = DocumentStatus.READY
            db.commit()
        except Exception as exc:
            logger.exception("Indexing failed for document %s", document_id)
            db.rollback()
            document.status = DocumentStatus.FAILED
            document.error = str(exc)[:1000]
            db.commit()


def reindex_stale_documents() -> None:
    """Index documents that are pending, were interrupted, or were embedded with a different model."""
    embedding_model = get_llm().embedding_model
    with SessionLocal() as db:
        stale = db.scalars(
            select(Document.id).where(
                Document.status.in_([DocumentStatus.PENDING, DocumentStatus.PROCESSING])
                | ((Document.status == DocumentStatus.READY) & (Document.embedding_model != embedding_model))
            )
        ).all()
    for document_id in stale:
        ingest_document(document_id)
