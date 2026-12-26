from __future__ import annotations

import logging
from typing import Any

from app.guardrails.base import BaseGuardrail, GuardrailBlocked, GuardrailContext
from app.guardrails.registry import GUARDRAILS
from app.models import Guardrail

logger = logging.getLogger(__name__)


class GuardrailChain:
    """Runs a node's rails in order and keeps one result row per check in `results`."""

    def __init__(self, rails: list[BaseGuardrail]) -> None:
        self._rails = rails
        self.results: list[dict[str, Any]] = []

    @classmethod
    def for_node(cls, rows: list[Guardrail]) -> GuardrailChain:
        rails = [GUARDRAILS[row.type](row.action, row.config) for row in rows if row.enabled and row.type in GUARDRAILS]
        return cls(rails)

    def run(self, stage: str, payload: dict[str, Any], ctx: GuardrailContext) -> dict[str, Any]:
        """Check the payload at one stage and return it, rewritten if a rail redacted it."""
        for rail in self._rails:
            if not rail.applies_to(stage):
                continue
            try:
                verdict = rail.check(stage, payload, ctx)
            except Exception as exc:
                # A rail that cannot run never counts as passed: it blocks when its action is not "warn".
                logger.warning("Guardrail %s could not run on '%s': %s", rail.type, ctx.node_label, exc)
                message = f"Guardrail could not run: {exc}"
                self._record(rail, stage, "error", message)
                if rail.action != "warn":
                    raise GuardrailBlocked(rail.type, message) from exc
                continue

            if verdict.violation is None:
                self._record(rail, stage, "passed", None, verdict.details)
            elif rail.action == "block":
                self._record(rail, stage, "blocked", verdict.violation, verdict.details)
                raise GuardrailBlocked(rail.type, verdict.violation)
            elif rail.action == "redact" and verdict.data is not None:
                self._record(rail, stage, "redacted", verdict.violation, verdict.details)
                payload = verdict.data
            else:
                self._record(rail, stage, "warned", verdict.violation, verdict.details)
        return payload

    def _record(self, rail: BaseGuardrail, stage: str, status: str, message: str | None, details: dict | None = None) -> None:
        self.results.append(
            {
                "type": rail.type,
                "label": rail.label,
                "stage": stage,
                "action": rail.action,
                "status": status,
                "message": message,
                "details": details or {},
            }
        )
