from pydantic import BaseModel, Field

from app.schemas.common import ORMModel, UTCDateTime


class KnowledgeBaseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = ""


class DocumentOut(ORMModel):
    id: str
    knowledge_base_id: str
    filename: str
    size_bytes: int
    status: str
    error: str | None
    chunk_count: int
    created_at: UTCDateTime


class KnowledgeBaseOut(ORMModel):
    id: str
    name: str
    description: str
    created_at: UTCDateTime
    documents: list[DocumentOut]


class QueryRequest(BaseModel):
    question: str = Field(min_length=1)
    top_k: int = Field(default=4, ge=1, le=10)
    generate_answer: bool = True


class QueryResult(BaseModel):
    document: str
    chunk_index: int
    content: str
    score: float
    similarity: float


class QueryResponse(BaseModel):
    answer: str | None
    results: list[QueryResult]
