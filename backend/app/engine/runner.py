from __future__ import annotations

import logging
import time
from typing import Any

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.engine.graph import WorkflowGraph, WorkflowValidationError
from app.guardrails.base import POST, PRE, GuardrailBlocked, GuardrailContext
from app.guardrails.chain import GuardrailChain
from app.llm.base import LLMClient, Usage
from app.llm.factory import get_llm
from app.models import Execution, ExecutionStatus, ExecutionStep, StepStatus, WorkflowNode
from app.models.common import utcnow
from app.nodes.base import RunContext
from app.nodes.registry import NODES

logger = logging.getLogger(__name__)


class StepFailed(Exception):
    """A node stopped the run; the message is what the user sees on the execution."""


def run_execution(execution_id: str) -> None:
    """Run one execution from start to finish; called as a background task with its own session."""
    with SessionLocal() as db:
        execution = db.get(Execution, execution_id)
        if execution is None:
            return
        execution.status = ExecutionStatus.RUNNING
        execution.started_at = utcnow()
        db.commit()
        try:
            execution.output_data = _run_graph(db, execution, get_llm())
            execution.status = ExecutionStatus.COMPLETED
        except (StepFailed, WorkflowValidationError) as exc:
            execution.status = ExecutionStatus.FAILED
            execution.error = str(exc)
        except Exception as exc:
            logger.exception("Execution %s crashed", execution_id)
            db.rollback()
            execution.status = ExecutionStatus.FAILED
            execution.error = f"Unexpected error: {exc}"
        execution.total_tokens = sum(step.prompt_tokens + step.completion_tokens for step in execution.steps)
        execution.finished_at = utcnow()
        db.commit()


def _run_graph(db: Session, execution: Execution, llm: LLMClient) -> dict[str, Any]:
    workflow = execution.workflow
    graph = WorkflowGraph(workflow.nodes, workflow.edges)
    graph.validate()

    data: dict[str, Any] = {"input": execution.input_data or {}}
    # Maps each node that ran to the branch it chose (None for nodes with a single output).
    ran: dict[str, str | None] = {}
    outputs: dict[str, dict[str, Any]] = {}
    last_output: dict[str, Any] = {}
    end_output: dict[str, Any] | None = None

    for sequence, node in enumerate(graph.topological_order()):
        live_parents = [
            edge.source_node_id
            for edge in graph.incoming(node.id)
            if edge.source_node_id in ran and ran[edge.source_node_id] in (None, edge.source_handle)
        ]
        if node.type != "start" and not live_parents:
            # Every path into this node went down a branch that was not taken.
            db.add(_new_step(execution, node, sequence, StepStatus.SKIPPED))
            db.commit()
            continue

        upstream = [outputs[parent] for parent in live_parents]
        output = _run_node(db, execution, node, sequence, data, upstream, llm)
        outputs[node.id] = output
        data[node.label] = output
        ran[node.id] = output.get("branch") if NODES[node.type].handles else None
        last_output = output
        if node.type == "end":
            end_output = output

    # The End node defines the result; without one the last node that ran does.
    return end_output if end_output is not None else last_output


def _run_node(
    db: Session,
    execution: Execution,
    node: WorkflowNode,
    sequence: int,
    data: dict[str, Any],
    upstream: list[dict[str, Any]],
    llm: LLMClient,
) -> dict[str, Any]:
    """Run one node inside its guardrail chain and record the step, whatever the outcome."""
    step = _new_step(execution, node, sequence, StepStatus.RUNNING)
    db.add(step)
    db.commit()

    implementation = NODES[node.type]
    usage = Usage()
    ctx = RunContext(db=db, llm=llm, data=data, usage=usage, upstream=upstream)
    chain = GuardrailChain.for_node(node.guardrails)
    started = time.perf_counter()
    failure: str | None = None
    output: dict[str, Any] = {}

    try:
        inputs = implementation.resolve_inputs(node.config, data)
        step.input_data = inputs
        guard_ctx = GuardrailContext(llm=llm, usage=usage, node_label=node.label)

        # Pre-run rails only see free-text inputs, so ids and numbers are never mistaken for content.
        text_inputs = {key: inputs[key] for key in implementation.text_keys() if key in inputs}
        inputs = {**inputs, **chain.run(PRE, text_inputs, guard_ctx)}
        step.input_data = inputs

        output = implementation.run(inputs, ctx)

        guard_ctx.inputs = inputs
        output = chain.run(POST, output, guard_ctx)
        step.output_data = output
        step.status = StepStatus.COMPLETED
    except GuardrailBlocked as exc:
        step.status = StepStatus.BLOCKED
        step.error = exc.message
        failure = f"Node '{node.label}' was blocked by the {exc.guardrail_type.replace('_', ' ')} guardrail: {exc.message}"
    except Exception as exc:
        logger.warning("Node '%s' failed: %s", node.label, exc)
        step.status = StepStatus.FAILED
        step.error = str(exc)
        failure = f"Node '{node.label}' failed: {exc}"

    step.guardrail_results = chain.results
    step.logs = ctx.logs
    step.prompt_tokens = usage.prompt_tokens
    step.completion_tokens = usage.completion_tokens
    step.duration_ms = int((time.perf_counter() - started) * 1000)
    step.finished_at = utcnow()
    db.commit()

    if failure:
        raise StepFailed(failure)
    return output


def _new_step(execution: Execution, node: WorkflowNode, sequence: int, status: str) -> ExecutionStep:
    now = utcnow()
    return ExecutionStep(
        execution_id=execution.id,
        sequence=sequence,
        node_id=node.id,
        node_label=node.label,
        node_type=node.type,
        status=status,
        started_at=now,
        finished_at=now if status == StepStatus.SKIPPED else None,
    )
