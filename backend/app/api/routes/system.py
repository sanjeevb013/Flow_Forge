from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.guardrails.registry import guardrail_specs
from app.llm.factory import get_llm
from app.models import Document, Execution, ExecutionStatus, KnowledgeBase, Workflow
from app.nodes.registry import node_specs
from app.tools.registry import tool_specs

router = APIRouter(tags=["system"])


@router.get("/health")
def health():
    llm = get_llm()
    return {"status": "ok", "llm_provider": llm.provider, "model": llm.model, "embedding_model": llm.embedding_model}


@router.get("/library")
def library():
    """Everything the builder can place: node types, guardrails and agent tools, with their settings."""
    return {"nodes": node_specs(), "guardrails": guardrail_specs(), "tools": tool_specs()}


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    def count(column, *conditions) -> int:
        return db.scalar(select(func.count(column)).where(*conditions)) or 0

    return {
        "workflows": count(Workflow.id),
        "knowledge_bases": count(KnowledgeBase.id),
        "documents": count(Document.id),
        "runs": count(Execution.id),
        "completed_runs": count(Execution.id, Execution.status == ExecutionStatus.COMPLETED),
        "failed_runs": count(Execution.id, Execution.status == ExecutionStatus.FAILED),
        # MySQL returns SUM as a Decimal, so it is converted before it is sent as JSON.
        "total_tokens": int(db.scalar(select(func.coalesce(func.sum(Execution.total_tokens), 0))) or 0),
    }
