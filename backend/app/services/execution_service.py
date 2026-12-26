from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.engine.graph import WorkflowGraph, WorkflowValidationError
from app.models import Execution, Workflow
from app.schemas.execution import ExecutionDetail, ExecutionSummary
from app.services.workflow_service import get_workflow


def create_execution(db: Session, workflow_id: str, input_data: dict[str, Any]) -> Execution:
    """Check the graph can run, then queue an execution for the background runner."""
    workflow = get_workflow(db, workflow_id)
    try:
        WorkflowGraph(workflow.nodes, workflow.edges).validate()
    except WorkflowValidationError as exc:
        raise HTTPException(status_code=400, detail=exc.problems) from exc
    execution = Execution(workflow_id=workflow.id, input_data=input_data)
    db.add(execution)
    db.commit()
    return execution


def list_executions(db: Session, workflow_id: str | None = None, limit: int = 50) -> list[ExecutionSummary]:
    query = select(Execution, Workflow.name).join(Workflow).order_by(Execution.created_at.desc()).limit(limit)
    if workflow_id:
        query = query.where(Execution.workflow_id == workflow_id)
    return [
        ExecutionSummary.model_validate(execution).model_copy(update={"workflow_name": name})
        for execution, name in db.execute(query).all()
    ]


def get_execution(db: Session, execution_id: str) -> ExecutionDetail:
    execution = db.scalar(
        select(Execution)
        .where(Execution.id == execution_id)
        .options(selectinload(Execution.steps), selectinload(Execution.workflow))
    )
    if execution is None:
        raise HTTPException(status_code=404, detail="Execution not found")
    return ExecutionDetail.model_validate(execution).model_copy(update={"workflow_name": execution.workflow.name})
