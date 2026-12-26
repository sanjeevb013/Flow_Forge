from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.llm.base import LLMClient
from app.models import Chunk, Document, DocumentStatus
from app.rag.bm25 import BM25

_RRF_K = 60
_CANDIDATES = 20


@dataclass
class RetrievedChunk:
    chunk_id: str
    document: str
    chunk_index: int
    content: str
    score: float
    similarity: float

    def to_dict(self) -> dict:
        return asdict(self)


def to_bytes(vector: list[float]) -> bytes:
    """Normalise an embedding and pack it as float32 so cosine similarity becomes a dot product."""
    array = np.asarray(vector, dtype=np.float32)
    norm = float(np.linalg.norm(array))
    return (array / norm if norm else array).tobytes()


def retrieve(db: Session, llm: LLMClient, knowledge_base_id: str, query: str, top_k: int = 4) -> list[RetrievedChunk]:
    """Hybrid search: dense cosine and BM25 rankings fused with Reciprocal Rank Fusion."""
    rows = db.execute(
        select(Chunk.id, Chunk.chunk_index, Chunk.content, Chunk.embedding, Document.filename)
        .join(Document, Chunk.document_id == Document.id)
        .where(
            Chunk.knowledge_base_id == knowledge_base_id,
            Document.status == DocumentStatus.READY,
            # Vectors from a different embedding model are not comparable with this query vector.
            Document.embedding_model == llm.embedding_model,
        )
    ).all()
    if not rows or not query.strip():
        return []

    query_bytes = to_bytes(llm.embed([query], for_query=True)[0])
    # Chunks embedded at a different vector size (after a config change) are skipped until they are re-indexed.
    rows = [row for row in rows if len(row.embedding) == len(query_bytes)]
    if not rows:
        return []
    query_vector = np.frombuffer(query_bytes, dtype=np.float32)
    matrix = np.vstack([np.frombuffer(row.embedding, dtype=np.float32) for row in rows])
    similarities = matrix @ query_vector
    keyword_scores = BM25([row.content for row in rows]).scores(query)

    dense_rank = np.argsort(-similarities)[:_CANDIDATES].tolist()
    keyword_rank = [i for i in np.argsort(-np.asarray(keyword_scores))[:_CANDIDATES].tolist() if keyword_scores[i] > 0]

    fused: dict[int, float] = {}
    for ranking in (dense_rank, keyword_rank):
        for position, index in enumerate(ranking):
            fused[index] = fused.get(index, 0.0) + 1.0 / (_RRF_K + position + 1)

    best = sorted(fused, key=lambda index: fused[index], reverse=True)[: max(1, top_k)]
    return [
        RetrievedChunk(
            chunk_id=rows[index].id,
            document=rows[index].filename,
            chunk_index=rows[index].chunk_index,
            content=rows[index].content,
            score=round(fused[index], 5),
            similarity=round(float(similarities[index]), 4),
        )
        for index in best
    ]
