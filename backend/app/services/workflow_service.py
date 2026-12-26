from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Execution, Guardrail, Workflow, WorkflowEdge, WorkflowNode
from app.models.common import utcnow
from app.schemas.workflow import WorkflowCreate, WorkflowSave, WorkflowSummary


def list_workflows(db: Session) -> list[WorkflowSummary]:
    node_count = select(func.count(WorkflowNode.id)).where(WorkflowNode.workflow_id == Workflow.id).scalar_subquery()
    run_count = select(func.count(Execution.id)).where(Execution.workflow_id == Workflow.id).scalar_subquery()
    rows = db.execute(select(Workflow, node_count, run_count).order_by(Workflow.updated_at.desc())).all()
    return [
        WorkflowSummary.model_validate(workflow).model_copy(update={"node_count": nodes, "run_count": runs})
        for workflow, nodes, runs in rows
    ]


def get_workflow(db: Session, workflow_id: str) -> Workflow:
    workflow = db.scalar(
        select(Workflow)
        .where(Workflow.id == workflow_id)
        .options(selectinload(Workflow.nodes).selectinload(WorkflowNode.guardrails), selectinload(Workflow.edges))
    )
    if workflow is None:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return workflow


def create_workflow(db: Session, payload: WorkflowCreate) -> Workflow:
    workflow = Workflow(name=payload.name.strip(), description=payload.description)
    # Every workflow needs a Start node, so new ones begin with it already placed.
    workflow.nodes.append(
        WorkflowNode(type="start", label="Start", config={"input_fields": "question"}, position_x=80, position_y=200)
    )
    db.add(workflow)
    db.commit()
    return get_workflow(db, workflow.id)


def save_workflow(db: Session, workflow_id: str, payload: WorkflowSave) -> Workflow:
    """Replace the stored graph with the one the builder sent."""
    workflow = get_workflow(db, workflow_id)

    node_ids = {node.id for node in payload.nodes}
    if len(node_ids) != len(payload.nodes):
        raise HTTPException(status_code=422, detail="Two nodes share the same id")
    for edge in payload.edges:
        if edge.source_node_id not in node_ids or edge.target_node_id not in node_ids:
            raise HTTPException(status_code=422, detail="A connection points at a node that does not exist")
    taken = db.scalars(
        select(WorkflowNode.id).where(WorkflowNode.id.in_(node_ids), WorkflowNode.workflow_id != workflow_id)
    ).first()
    if taken:
        raise HTTPException(status_code=422, detail="A node id is already used by another workflow")

    workflow.name = payload.name.strip()
    workflow.description = payload.description
    workflow.updated_at = utcnow()

    # Edges reference nodes, so they are removed first and the deletes flushed before re-inserting.
    workflow.edges.clear()
    db.flush()
    workflow.nodes.clear()
    db.flush()

    for node in payload.nodes:
        workflow.nodes.append(
            WorkflowNode(
                id=node.id,
                type=node.type,
                label=node.label.strip(),
                config=node.config,
                position_x=node.position_x,
                position_y=node.position_y,
                guardrails=[
                    Guardrail(type=rail.type, action=rail.action, config=rail.config, enabled=rail.enabled, position=position)
                    for position, rail in enumerate(node.guardrails)
                ],
            )
        )
    db.flush()
    for edge in payload.edges:
        workflow.edges.append(
            WorkflowEdge(
                id=edge.id,
                source_node_id=edge.source_node_id,
                target_node_id=edge.target_node_id,
                source_handle=edge.source_handle,
            )
        )
    db.commit()
    db.expire_all()
    return get_workflow(db, workflow_id)


def delete_workflow(db: Session, workflow_id: str) -> None:
    db.delete(get_workflow(db, workflow_id))
    db.commit()
