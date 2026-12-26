from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.llm.base import LLMError
from app.llm.factory import get_llm
from app.rag.answer import answer_question
from app.rag.ingest import ingest_document
from app.rag.retriever import retrieve
from app.schemas.knowledge import DocumentOut, KnowledgeBaseCreate, KnowledgeBaseOut, QueryRequest, QueryResponse
from app.services import knowledge_service

router = APIRouter(prefix="/knowledge-bases", tags=["knowledge"])


@router.get("", response_model=list[KnowledgeBaseOut])
def list_knowledge_bases(db: Session = Depends(get_db)):
    return knowledge_service.list_knowledge_bases(db)


@router.post("", response_model=KnowledgeBaseOut, status_code=status.HTTP_201_CREATED)
def create_knowledge_base(payload: KnowledgeBaseCreate, db: Session = Depends(get_db)):
    return knowledge_service.create_knowledge_base(db, payload)


@router.delete("/{knowledge_base_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_knowledge_base(knowledge_base_id: str, db: Session = Depends(get_db)):
    knowledge_service.delete_knowledge_base(db, knowledge_base_id)


@router.post("/{knowledge_base_id}/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
def upload_document(knowledge_base_id: str, file: UploadFile, background: BackgroundTasks, db: Session = Depends(get_db)):
    """Store the file and index it in the background; the document status shows progress."""
    document = knowledge_service.add_document(db, knowledge_base_id, file.filename or "document", file.file.read())
    background.add_task(ingest_document, document.id)
    return document


@router.post("/documents/{document_id}/reindex", response_model=DocumentOut)
def reindex_document(document_id: str, background: BackgroundTasks, db: Session = Depends(get_db)):
    document = knowledge_service.get_document(db, document_id)
    background.add_task(ingest_document, document.id)
    return document


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: str, db: Session = Depends(get_db)):
    knowledge_service.delete_document(db, document_id)


@router.post("/{knowledge_base_id}/query", response_model=QueryResponse)
def query_knowledge_base(knowledge_base_id: str, payload: QueryRequest, db: Session = Depends(get_db)):
    """Try retrieval directly, without building a workflow."""
    knowledge_service.get_knowledge_base(db, knowledge_base_id)
    llm = get_llm()
    try:
        chunks = retrieve(db, llm, knowledge_base_id, payload.question, payload.top_k)
        answer = answer_question(llm, payload.question, chunks).text if payload.generate_answer else None
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return QueryResponse(answer=answer, results=[chunk.to_dict() for chunk in chunks])
