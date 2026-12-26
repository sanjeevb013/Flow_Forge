from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.execution import ExecutionDetail, ExecutionSummary
from app.services import execution_service

router = APIRouter(prefix="/executions", tags=["executions"])


@router.get("", response_model=list[ExecutionSummary])
def list_executions(
    workflow_id: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return execution_service.list_executions(db, workflow_id, limit)


@router.get("/{execution_id}", response_model=ExecutionDetail)
def get_execution(execution_id: str, db: Session = Depends(get_db)):
    return execution_service.get_execution(db, execution_id)
