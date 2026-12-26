from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Any, TypeVar

from google import genai
from google.genai import errors, types

from app.llm.base import LLMClient, LLMError, LLMResult, ToolCall, ToolExecutor, ToolRunResult, ToolSpec

logger = logging.getLogger(__name__)

T = TypeVar("T")

_RETRYABLE_CODES = {429, 500, 503}
_EMBED_BATCH = 50


class GeminiClient(LLMClient):
    """Google Gemini through the google-genai SDK: text, function calling and embeddings."""

    provider = "gemini"

    def __init__(self, api_key: str, model: str, embedding_model: str, embedding_dim: int) -> None:
        self._client = genai.Client(api_key=api_key)
        self.model = model
        self.embedding_model = embedding_model
        self._embedding_dim = embedding_dim

    def generate(
        self, prompt: str, *, system: str | None = None, temperature: float = 0.3, json_mode: bool = False
    ) -> LLMResult:
        config = types.GenerateContentConfig(
            system_instruction=system or None,
            temperature=temperature,
            response_mime_type="application/json" if json_mode else None,
        )
        response = self._call(
            lambda: self._client.models.generate_content(model=self.model, contents=prompt, config=config)
        )
        prompt_tokens, completion_tokens = _token_counts(response)
        return LLMResult(text=response.text or "", prompt_tokens=prompt_tokens, completion_tokens=completion_tokens)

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
        declarations = [
            types.FunctionDeclaration(name=t.name, description=t.description, parameters_json_schema=t.parameters)
            for t in tools
        ]
        config = types.GenerateContentConfig(
            system_instruction=system or None,
            temperature=temperature,
            tools=[types.Tool(function_declarations=declarations)],
            # The loop below runs the tools itself so every call lands in the step trace.
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        contents: list[Any] = [types.Content(role="user", parts=[types.Part.from_text(text=prompt)])]
        result = ToolRunResult(text="")

        for _ in range(max_steps):
            response = self._call(
                lambda: self._client.models.generate_content(model=self.model, contents=contents, config=config)
            )
            prompt_tokens, completion_tokens = _token_counts(response)
            result.prompt_tokens += prompt_tokens
            result.completion_tokens += completion_tokens

            calls = response.function_calls or []
            if not calls:
                result.text = response.text or ""
                return result

            # The model turn is appended untouched so its thought signatures survive the round trip.
            contents.append(response.candidates[0].content)
            reply_parts = []
            for call in calls:
                args = dict(call.args or {})
                output = execute(call.name, args)
                result.calls.append(ToolCall(tool=call.name, args=args, result=output))
                reply_parts.append(types.Part.from_function_response(name=call.name, response=output))
            contents.append(types.Content(role="user", parts=reply_parts))

        result.text = "Stopped before a final answer: the agent reached its tool-step limit."
        return result

    def embed(self, texts: list[str], *, for_query: bool = False) -> list[list[float]]:
        config = types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY" if for_query else "RETRIEVAL_DOCUMENT",
            output_dimensionality=self._embedding_dim,
        )
        vectors: list[list[float]] = []
        for start in range(0, len(texts), _EMBED_BATCH):
            batch = texts[start : start + _EMBED_BATCH]
            response = self._call(
                lambda batch=batch: self._client.models.embed_content(
                    model=self.embedding_model, contents=batch, config=config
                )
            )
            vectors.extend(list(item.values or []) for item in response.embeddings or [])
        if len(vectors) != len(texts):
            raise LLMError(f"Gemini returned {len(vectors)} embeddings for {len(texts)} texts")
        return vectors

    @staticmethod
    def _call(request: Callable[[], T], attempts: int = 3) -> T:
        """Run a request, backing off on rate limits and transient server errors."""
        for attempt in range(1, attempts + 1):
            try:
                return request()
            except errors.APIError as exc:
                code = getattr(exc, "code", None)
                if code in _RETRYABLE_CODES and attempt < attempts:
                    wait = 2**attempt
                    logger.warning("Gemini returned %s, retrying in %ss", code, wait)
                    time.sleep(wait)
                    continue
                raise LLMError(f"Gemini request failed ({code}): {getattr(exc, 'message', None) or exc}") from exc
            except Exception as exc:
                raise LLMError(f"Gemini request failed: {exc}") from exc
        raise LLMError("Gemini request failed")


def _token_counts(response: Any) -> tuple[int, int]:
    usage = getattr(response, "usage_metadata", None)
    if usage is None:
        return 0, 0
    # Thinking tokens are billed as output, so they are counted with the completion.
    completion = (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0)
    return usage.prompt_token_count or 0, completion
