import re
from collections import Counter
from typing import Any

from app.core.fields import Field
from app.guardrails.base import POST, PRE, BaseGuardrail, GuardrailContext, Verdict
from app.guardrails.text import map_strings

_PATTERNS: dict[str, re.Pattern[str]] = {
    "email": re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"),
    "credit_card": re.compile(r"\b(?:\d[ -]?){13,16}\b"),
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "phone": re.compile(r"(?<![\w.-])(?:\+\d{1,3}[ -]?)?(?:\(\d{2,4}\)[ -]?)?\d{3,5}[ -]?\d{3,4}[ -]?\d{3,4}(?![\w-]|\.\d)"),
    "ip_address": re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b"),
}


class PIIDetector(BaseGuardrail):
    type = "pii_detector"
    label = "PII detector"
    description = "Finds emails, phone numbers, card numbers, SSNs and IP addresses, then warns, blocks or masks them."
    actions = ("redact", "warn", "block")
    fields = [
        Field(
            key="entities",
            label="Detect",
            type="multiselect",
            default=["email", "phone", "credit_card", "ssn"],
            options=[
                {"value": "email", "label": "Email address"},
                {"value": "phone", "label": "Phone number"},
                {"value": "credit_card", "label": "Credit card number"},
                {"value": "ssn", "label": "Social security number"},
                {"value": "ip_address", "label": "IP address"},
            ],
        ),
        Field(
            key="apply_to",
            label="Check",
            type="select",
            default="both",
            options=[
                {"value": "both", "label": "Input and output"},
                {"value": "input", "label": "Input only"},
                {"value": "output", "label": "Output only"},
            ],
        ),
    ]

    def applies_to(self, stage: str) -> bool:
        wanted = {"input": (PRE,), "output": (POST,)}.get(self.config.get("apply_to"), (PRE, POST))
        return stage in wanted

    def check(self, stage: str, payload: dict[str, Any], ctx: GuardrailContext) -> Verdict:
        selected = self.config.get("entities") or []
        # Pattern order matters: card and SSN digits are masked before the looser phone pattern runs.
        entities = [name for name in _PATTERNS if name in selected]
        found: Counter[str] = Counter()

        def mask(text: str) -> str:
            for name in entities:
                text = _PATTERNS[name].sub(lambda match, name=name: replace(name, match), text)
            return text

        def replace(name: str, match: re.Match[str]) -> str:
            # Card-like digit runs only count when they pass the Luhn checksum.
            if name == "credit_card" and not _luhn_valid(match.group(0)):
                return match.group(0)
            found[name] += 1
            return f"[{name.upper()}]"

        redacted = map_strings(payload, mask)
        hits = {name: count for name, count in found.items() if count}
        if not hits:
            return Verdict()
        summary = ", ".join(f"{count} {name.replace('_', ' ')}" for name, count in hits.items())
        return Verdict(
            violation=f"Personal data found in the node {'input' if stage == PRE else 'output'}: {summary}",
            data=redacted if self.action == "redact" else None,
            details={"found": hits},
        )


def _luhn_valid(candidate: str) -> bool:
    digits = [int(char) for char in candidate if char.isdigit()]
    if not 13 <= len(digits) <= 16:
        return False
    total = 0
    for position, digit in enumerate(reversed(digits)):
        if position % 2 == 1:
            digit = digit * 2 - 9 if digit > 4 else digit * 2
        total += digit
    return total % 10 == 0
