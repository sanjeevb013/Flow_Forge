from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


class LLMError(Exception):
    """The model provider could not complete a request."""


@dataclass
class Usage:
    """Token counter shared by every model call made on behalf of one step."""

    prompt_tokens: int = 0
    completion_tokens: int = 0

    def add(self, prompt_tokens: int, completion_tokens: int) -> None:
        self.prompt_tokens += prompt_tokens
        self.completion_tokens += completion_tokens

    @property
    def total(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass
class LLMResult:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0


@dataclass
class ToolSpec:
    """A function the model may call, described with a JSON schema."""

    name: str
    description: str
    parameters: dict[str, Any]


@dataclass
class ToolCall:
    tool: str
    args: dict[str, Any]
    result: dict[str, Any]


@dataclass
class ToolRunResult:
    text: str
    calls: list[ToolCall] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0


ToolExecutor = Callable[[str, dict[str, Any]], dict[str, Any]]


class LLMClient(ABC):
    """The only interface the rest of the app uses to reach a model."""

    provider: str = ""
    model: str = ""
    embedding_model: str = ""

    @abstractmethod
    def generate(
        self, prompt: str, *, system: str | None = None, temperature: float = 0.3, json_mode: bool = False
    ) -> LLMResult: ...

    @abstractmethod
    def run_tools(
        self,
        prompt: str,
        *,
        tools: list[ToolSpec],
        execute: ToolExecutor,
        system: str | None = None,
        max_steps: int = 5,
        temperature: float = 0.2,
    ) -> ToolRunResult: ...

    @abstractmethod
    def embed(self, texts: list[str], *, for_query: bool = False) -> list[list[float]]: ...
