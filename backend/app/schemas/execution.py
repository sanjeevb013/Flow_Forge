from typing import Any

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel, UTCDateTime


class RunRequest(BaseModel):
    input_data: dict[str, Any] = Field(default_factory=dict)


class StepOut(ORMModel):
    id: str
    sequence: int
    node_id: str
    node_label: str
    node_type: str
    status: str
    input_data: dict[str, Any] | None
    output_data: dict[str, Any] | None
    error: str | None
    guardrail_results: list[dict[str, Any]]
    logs: list[str]
    prompt_tokens: int
    completion_tokens: int
    duration_ms: int


class ExecutionSummary(ORMModel):
    id: str
    workflow_id: str
    workflow_name: str = ""
    status: str
    error: str | None
    total_tokens: int
    created_at: UTCDateTime
    started_at: UTCDateTime | None
    finished_at: UTCDateTime | None


class ExecutionDetail(ExecutionSummary):
    input_data: dict[str, Any]
    output_data: dict[str, Any] | None
    steps: list[StepOut]
