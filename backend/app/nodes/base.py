from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from app.core.fields import Field
from app.engine.templating import render_deep
from app.llm.base import LLMClient, Usage

_TEXT_FIELD_TYPES = {"text", "textarea"}


@dataclass
class RunContext:
    """Everything a node may touch while it runs."""

    db: Session
    llm: LLMClient
    data: dict[str, Any]
    usage: Usage = field(default_factory=Usage)
    logs: list[str] = field(default_factory=list)
    # Outputs of the nodes directly upstream that actually ran.
    upstream: list[dict[str, Any]] = field(default_factory=list)

    def log(self, message: str) -> None:
        self.logs.append(message)


class BaseNode(ABC):
    """A node type. Subclasses describe their settings in `fields` and do their work in `run`."""

    type: str = ""
    label: str = ""
    category: str = ""
    description: str = ""
    fields: list[Field] = []
    # Named outputs for branching nodes; empty means a single unnamed output.
    handles: list[str] = []
    # Keys of the output dict, shown in the UI as available template variables.
    outputs: list[str] = []

    def resolve_inputs(self, config: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
        """Fill in defaults, then render `{{ }}` templates against the run data."""
        merged = {f.key: f.default for f in self.fields} | (config or {})
        return render_deep(merged, data)

    def text_keys(self) -> list[str]:
        """Inputs that carry free text, which is what the pre-run guardrails inspect."""
        return [f.key for f in self.fields if f.type in _TEXT_FIELD_TYPES]

    @abstractmethod
    def run(self, inputs: dict[str, Any], ctx: RunContext) -> dict[str, Any]: ...

    @classmethod
    def spec(cls) -> dict[str, Any]:
        return {
            "type": cls.type,
            "label": cls.label,
            "category": cls.category,
            "description": cls.description,
            "fields": [f.to_dict() for f in cls.fields],
            "handles": cls.handles,
            "outputs": cls.outputs,
        }
