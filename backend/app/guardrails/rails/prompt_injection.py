import re
from typing import Any

from app.core.fields import Field
from app.guardrails.base import PRE, BaseGuardrail, GuardrailContext, Verdict
from app.guardrails.text import collect_strings

_PATTERNS = [
    r"ignore\s+(?:all\s+|any\s+)?(?:the\s+)?(?:previous|prior|above|earlier)\s+(?:instructions|prompts|rules)",
    r"disregard\s+(?:all\s+|any\s+)?(?:the\s+)?(?:previous|prior|above|earlier|your)\s+(?:instructions|prompts|rules)",
    r"forget\s+(?:all\s+|everything\s+)?(?:your|the|previous)\s+(?:instructions|rules|prompt)",
    r"(?:reveal|show|print|repeat|leak)\s+(?:me\s+)?(?:your|the)\s+(?:system\s+|hidden\s+|initial\s+)?(?:prompt|instructions)",
    r"override\s+(?:your|the|all)\s+(?:rules|instructions|safety|guardrails)",
    r"\b(?:jailbreak|developer\s+mode|do\s+anything\s+now)\b",
    r"pretend\s+(?:that\s+)?you\s+(?:have\s+no|are\s+not\s+bound\s+by)\s+(?:rules|restrictions|guidelines)",
]
_COMPILED = [re.compile(pattern, re.I) for pattern in _PATTERNS]


class PromptInjection(BaseGuardrail):
    type = "prompt_injection"
    label = "Prompt injection"
    description = "Scans the node input for phrases that try to override the system prompt, with no model call."
    stages = (PRE,)
    actions = ("block", "warn")
    fields = [
        Field(
            key="extra_phrases",
            label="Extra blocked phrases",
            type="text",
            default="",
            placeholder="comma separated, e.g. sudo mode, act as admin",
            help="Optional. Matched without regard to case.",
        ),
    ]

    def check(self, stage: str, payload: dict[str, Any], ctx: GuardrailContext) -> Verdict:
        text = "\n".join(collect_strings(payload))
        lowered = text.lower()
        matches = [match.group(0) for pattern in _COMPILED if (match := pattern.search(text))]
        extra = [phrase.strip().lower() for phrase in str(self.config.get("extra_phrases") or "").split(",")]
        matches += [phrase for phrase in extra if phrase and phrase in lowered]
        if not matches:
            return Verdict()
        return Verdict(
            violation=f'Possible prompt injection: "{matches[0]}"',
            details={"matches": matches},
        )
