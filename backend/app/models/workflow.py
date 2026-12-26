from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.common import Timestamp, new_id, utcnow


class Workflow(Base):
    """A saved graph of nodes and edges."""

    __tablename__ = "workflows"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow, onupdate=utcnow)

    nodes: Mapped[list[WorkflowNode]] = relationship(
        back_populates="workflow", cascade="all, delete-orphan", order_by="WorkflowNode.position_x"
    )
    edges: Mapped[list[WorkflowEdge]] = relationship(back_populates="workflow", cascade="all, delete-orphan")
    executions: Mapped[list["Execution"]] = relationship(  # noqa: F821
        back_populates="workflow", cascade="all, delete-orphan"
    )


class WorkflowNode(Base):
    """One step on the canvas; `type` selects the implementation in app.nodes."""

    __tablename__ = "workflow_nodes"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_id)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(40))
    label: Mapped[str] = mapped_column(String(120))
    config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    position_x: Mapped[float] = mapped_column(Float, default=0)
    position_y: Mapped[float] = mapped_column(Float, default=0)

    workflow: Mapped[Workflow] = relationship(back_populates="nodes")
    guardrails: Mapped[list[Guardrail]] = relationship(
        back_populates="node", cascade="all, delete-orphan", order_by="Guardrail.position"
    )


class WorkflowEdge(Base):
    """A directed connection; `source_handle` names the branch of a condition node."""

    __tablename__ = "workflow_edges"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_id)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.id", ondelete="CASCADE"), index=True)
    source_node_id: Mapped[str] = mapped_column(ForeignKey("workflow_nodes.id", ondelete="CASCADE"))
    target_node_id: Mapped[str] = mapped_column(ForeignKey("workflow_nodes.id", ondelete="CASCADE"))
    source_handle: Mapped[str | None] = mapped_column(String(20), nullable=True)

    workflow: Mapped[Workflow] = relationship(back_populates="edges")
    # These relationships also tell the ORM to insert nodes before the edges that reference them.
    source_node: Mapped[WorkflowNode] = relationship(foreign_keys=[source_node_id])
    target_node: Mapped[WorkflowNode] = relationship(foreign_keys=[target_node_id])


class Guardrail(Base):
    """A safety check attached to a node; `type` selects the rail in app.guardrails."""

    __tablename__ = "guardrails"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    node_id: Mapped[str] = mapped_column(ForeignKey("workflow_nodes.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(40))
    action: Mapped[str] = mapped_column(String(20), default="warn")
    config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    position: Mapped[int] = mapped_column(Integer, default=0)

    node: Mapped[WorkflowNode] = relationship(back_populates="guardrails")
