from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.llm.base import LLMClient, ToolSpec


@dataclass
class ToolContext:
    """Resources a tool may need while an agent is running."""

    db: Session
    llm: LLMClient
    knowledge_base_id: str | None = None


@dataclass
class Tool:
    """A local function an agent can call; none of them reach an outside service."""

    name: str
    label: str
    description: str
    parameters: dict[str, Any]
    handler: Callable[[dict[str, Any], ToolContext], dict[str, Any]]

    def to_llm_spec(self) -> ToolSpec:
        return ToolSpec(name=self.name, description=self.description, parameters=self.parameters)

    def spec(self) -> dict[str, Any]:
        return {"name": self.name, "label": self.label, "description": self.description}
