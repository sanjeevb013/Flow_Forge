from fastapi import APIRouter, BackgroundTasks, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.engine.runner import run_execution
from app.schemas.execution import ExecutionSummary, RunRequest
from app.schemas.workflow import WorkflowCreate, WorkflowDetail, WorkflowSave, WorkflowSummary
from app.services import execution_service, workflow_service

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.get("", response_model=list[WorkflowSummary])
def list_workflows(db: Session = Depends(get_db)):
    return workflow_service.list_workflows(db)


@router.post("", response_model=WorkflowDetail, status_code=status.HTTP_201_CREATED)
def create_workflow(payload: WorkflowCreate, db: Session = Depends(get_db)):
    return workflow_service.create_workflow(db, payload)


@router.get("/{workflow_id}", response_model=WorkflowDetail)
def get_workflow(workflow_id: str, db: Session = Depends(get_db)):
    return workflow_service.get_workflow(db, workflow_id)


@router.put("/{workflow_id}", response_model=WorkflowDetail)
def save_workflow(workflow_id: str, payload: WorkflowSave, db: Session = Depends(get_db)):
    return workflow_service.save_workflow(db, workflow_id, payload)


@router.delete("/{workflow_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workflow(workflow_id: str, db: Session = Depends(get_db)):
    workflow_service.delete_workflow(db, workflow_id)


@router.post("/{workflow_id}/run", response_model=ExecutionSummary, status_code=status.HTTP_202_ACCEPTED)
def run_workflow(workflow_id: str, payload: RunRequest, background: BackgroundTasks, db: Session = Depends(get_db)):
    """Queue a run and return at once; poll GET /executions/{id} for progress."""
    execution = execution_service.create_execution(db, workflow_id, payload.input_data)
    background.add_task(run_execution, execution.id)
    return execution
