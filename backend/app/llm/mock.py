from __future__ import annotations

import hashlib
import json
import math
import re

from app.llm.base import LLMClient, LLMResult, ToolCall, ToolExecutor, ToolRunResult, ToolSpec

_WORD = re.compile(r"[a-z0-9]+")
_MATH = re.compile(r"\d[\d\s.+\-*/()%]*[+\-*/%][\d\s.+\-*/()%]*\d")
_QUOTED_KEY = re.compile(r'"([a-z_]{2,30})"')
_CONTEXT = re.compile(r"\[1\]\s*(.+?)(?:\n\[2\]|\n\nQuestion:|\Z)", re.S)


class MockClient(LLMClient):
    """Offline stand-in used by the tests and when no API key is set; answers are canned, not intelligent."""

    provider = "mock"
    model = "mock-llm"
    embedding_model = "mock-hash-embedding"

    def __init__(self, embedding_dim: int = 256) -> None:
        self._dim = embedding_dim

    def generate(
        self, prompt: str, *, system: str | None = None, temperature: float = 0.3, json_mode: bool = False
    ) -> LLMResult:
        if json_mode:
            # Echo back any quoted key names the prompt asks for, so schema checks can pass offline.
            requested = {key: "mock" for key in _QUOTED_KEY.findall(prompt)}
            text = json.dumps({**requested, "score": 1.0, "unsupported_claims": []})
        else:
            passage = _CONTEXT.search(prompt)
            if passage:
                text = f"(mock answer) {' '.join(passage.group(1).split())[:320]} [1]"
            else:
                text = f"(mock answer) {' '.join(prompt.split())[:320]}"
        return LLMResult(text=text, prompt_tokens=_count(prompt) + _count(system or ""), completion_tokens=_count(text))

    def run_tools(
        self,
        prompt: str,
        *,
        tools: list[ToolSpec],
        execute: ToolExecutor,
        system: str | None = None,
        max_steps: int = 5,
        temperature: float = 0.2,
    ) -> ToolRunResult:
        names = {tool.name for tool in tools}
        result = ToolRunResult(text="", prompt_tokens=_count(prompt))
        expression = _MATH.search(prompt)
        if "calculator" in names and expression:
            args = {"expression": expression.group(0).strip()}
            output = execute("calculator", args)
            result.calls.append(ToolCall(tool="calculator", args=args, result=output))
            result.text = f"(mock answer) {args['expression']} = {output.get('result', output.get('error'))}"
        elif "knowledge_search" in names:
            args = {"query": prompt[:200]}
            output = execute("knowledge_search", args)
            result.calls.append(ToolCall(tool="knowledge_search", args=args, result=output))
            passages = output.get("results") or []
            found = passages[0]["content"][:320] if passages else "nothing relevant in the knowledge base"
            result.text = f"(mock answer) {found}"
        else:
            result.text = self.generate(prompt, system=system).text
        result.completion_tokens = _count(result.text)
        return result

    def embed(self, texts: list[str], *, for_query: bool = False) -> list[list[float]]:
        return [self._hash_embedding(text) for text in texts]

    def _hash_embedding(self, text: str) -> list[float]:
        """Bag-of-words hashed into a fixed vector, so similar wording still lands close together."""
        vector = [0.0] * self._dim
        for word in _WORD.findall(text.lower()):
            bucket = int(hashlib.md5(word.encode()).hexdigest(), 16) % self._dim
            vector[bucket] += 1.0
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


def _count(text: str) -> int:
    return len(text.split())
