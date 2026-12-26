import re
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.models import Document, KnowledgeBase
from app.models.common import new_id
from app.rag.loader import SUPPORTED_SUFFIXES
from app.schemas.knowledge import KnowledgeBaseCreate

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
_UNSAFE = re.compile(r"[^\w.\- ]")


def list_knowledge_bases(db: Session) -> list[KnowledgeBase]:
    query = select(KnowledgeBase).options(selectinload(KnowledgeBase.documents)).order_by(KnowledgeBase.created_at)
    return list(db.scalars(query).all())


def get_knowledge_base(db: Session, knowledge_base_id: str) -> KnowledgeBase:
    knowledge_base = db.get(KnowledgeBase, knowledge_base_id)
    if knowledge_base is None:
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    return knowledge_base


def create_knowledge_base(db: Session, payload: KnowledgeBaseCreate) -> KnowledgeBase:
    knowledge_base = KnowledgeBase(name=payload.name.strip(), description=payload.description)
    db.add(knowledge_base)
    db.commit()
    return knowledge_base


def delete_knowledge_base(db: Session, knowledge_base_id: str) -> None:
    knowledge_base = get_knowledge_base(db, knowledge_base_id)
    paths = [document.storage_path for document in knowledge_base.documents]
    db.delete(knowledge_base)
    db.commit()
    for path in paths:
        Path(path).unlink(missing_ok=True)


def add_document(db: Session, knowledge_base_id: str, filename: str, content: bytes) -> Document:
    """Store a file on disk and create its row; indexing happens afterwards in the background."""
    get_knowledge_base(db, knowledge_base_id)
    # Only the base name is kept, with unusual characters replaced, so a crafted name cannot leave the upload folder.
    safe_name = _UNSAFE.sub("_", Path(filename or "document").name) or "document"
    if Path(safe_name).suffix.lower() not in SUPPORTED_SUFFIXES:
        raise HTTPException(status_code=400, detail=f"Unsupported file type. Use {', '.join(sorted(SUPPORTED_SUFFIXES))}.")
    if not content:
        raise HTTPException(status_code=400, detail="The file is empty")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="The file is larger than 10 MB")

    document_id = new_id()
    upload_dir = get_settings().upload_dir
    upload_dir.mkdir(parents=True, exist_ok=True)
    path = upload_dir / f"{document_id}_{safe_name}"
    path.write_bytes(content)

    document = Document(
        id=document_id,
        knowledge_base_id=knowledge_base_id,
        filename=safe_name,
        storage_path=str(path),
        size_bytes=len(content),
    )
    db.add(document)
    db.commit()
    return document


def get_document(db: Session, document_id: str) -> Document:
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


def delete_document(db: Session, document_id: str) -> None:
    document = get_document(db, document_id)
    path = document.storage_path
    db.delete(document)
    db.commit()
    Path(path).unlink(missing_ok=True)
