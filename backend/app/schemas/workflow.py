from typing import Any

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel, UTCDateTime


class GuardrailIn(BaseModel):
    type: str
    action: str = "warn"
    config: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True


class GuardrailOut(ORMModel, GuardrailIn):
    id: str


class NodeIn(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    type: str
    label: str = Field(min_length=1, max_length=120)
    config: dict[str, Any] = Field(default_factory=dict)
    position_x: float = 0
    position_y: float = 0
    guardrails: list[GuardrailIn] = Field(default_factory=list)


class NodeOut(ORMModel, NodeIn):
    guardrails: list[GuardrailOut] = Field(default_factory=list)


class EdgeIn(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    source_node_id: str
    target_node_id: str
    source_handle: str | None = None


class EdgeOut(ORMModel, EdgeIn):
    pass


class WorkflowCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = ""


class WorkflowSave(WorkflowCreate):
    """The whole graph; saving replaces the stored nodes and edges with these."""

    nodes: list[NodeIn] = Field(default_factory=list)
    edges: list[EdgeIn] = Field(default_factory=list)


class WorkflowSummary(ORMModel):
    id: str
    name: str
    description: str
    node_count: int = 0
    run_count: int = 0
    created_at: UTCDateTime
    updated_at: UTCDateTime


class WorkflowDetail(ORMModel):
    id: str
    name: str
    description: str
    nodes: list[NodeOut]
    edges: list[EdgeOut]
    created_at: UTCDateTime
    updated_at: UTCDateTime
