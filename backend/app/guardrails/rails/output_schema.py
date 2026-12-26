import json
from typing import Any

from app.core.fields import Field
from app.guardrails.base import POST, BaseGuardrail, GuardrailContext, Verdict


def parse_json_text(text: str) -> Any:
    """Parse JSON that a model may have wrapped in a Markdown code fence."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0]
    return json.loads(cleaned)


class OutputSchema(BaseGuardrail):
    type = "output_schema"
    label = "Output schema"
    description = "Requires the node output to be a JSON object containing the keys you list."
    stages = (POST,)
    actions = ("block", "warn")
    fields = [
        Field(
            key="required_keys",
            label="Required keys",
            type="text",
            default="",
            placeholder="comma separated, e.g. category, urgency",
        ),
    ]

    def check(self, stage: str, payload: dict[str, Any], ctx: GuardrailContext) -> Verdict:
        document = payload.get("json")
        if not isinstance(document, dict):
            try:
                document = parse_json_text(str(payload.get("text") or ""))
            except ValueError:
                return Verdict(violation="Output is not valid JSON")
        if not isinstance(document, dict):
            return Verdict(violation="Output is JSON but not an object")

        required = [key.strip() for key in str(self.config.get("required_keys") or "").split(",") if key.strip()]
        missing = [key for key in required if document.get(key) in (None, "")]
        if missing:
            return Verdict(violation=f"Output is missing required keys: {', '.join(missing)}", details={"missing": missing})
        return Verdict()
