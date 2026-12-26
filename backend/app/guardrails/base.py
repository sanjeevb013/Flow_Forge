from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.core.fields import Field
from app.llm.base import LLMClient, Usage

PRE = "pre"
POST = "post"


class GuardrailError(Exception):
    """A rail could not reach a verdict, for example because its model call failed."""


class GuardrailBlocked(Exception):
    """A rail whose action is 'block' was violated, so the node must not continue."""

    def __init__(self, guardrail_type: str, message: str) -> None:
        self.guardrail_type = guardrail_type
        self.message = message
        super().__init__(message)


@dataclass
class GuardrailContext:
    """What a rail may use: the model client, the step's token counter and the node's inputs."""

    llm: LLMClient
    usage: Usage
    node_label: str
    inputs: dict[str, Any] = field(default_factory=dict)


@dataclass
class Verdict:
    """Result of one check: no violation means it passed; `data` replaces the payload when a rail rewrites it."""

    violation: str | None = None
    data: dict[str, Any] | None = None
    details: dict[str, Any] = field(default_factory=dict)


class BaseGuardrail(ABC):
    """A check that runs on a node's inputs (pre), its output (post), or both."""

    type: str = ""
    label: str = ""
    description: str = ""
    stages: tuple[str, ...] = (PRE, POST)
    actions: tuple[str, ...] = ("warn", "block")
    fields: list[Field] = []

    def __init__(self, action: str, config: dict[str, Any]) -> None:
        self.action = action if action in self.actions else self.actions[0]
        self.config = {f.key: f.default for f in self.fields} | (config or {})

    def applies_to(self, stage: str) -> bool:
        return stage in self.stages

    @abstractmethod
    def check(self, stage: str, payload: dict[str, Any], ctx: GuardrailContext) -> Verdict: ...

    @classmethod
    def spec(cls) -> dict[str, Any]:
        return {
            "type": cls.type,
            "label": cls.label,
            "description": cls.description,
            "stages": list(cls.stages),
            "actions": list(cls.actions),
            "fields": [f.to_dict() for f in cls.fields],
        }
