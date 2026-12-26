from typing import Any

from app.core.fields import Field
from app.guardrails.base import POST, BaseGuardrail, GuardrailContext, GuardrailError, Verdict
from app.guardrails.rails.output_schema import parse_json_text

_JUDGE_SYSTEM = (
    "You are a strict fact-checker. Compare an answer with the source passages it was written from. "
    'Reply with JSON only: {"score": <number from 0 to 1>, "unsupported_claims": [<short strings>]}. '
    "The score is the share of the answer's factual claims that the passages directly support. "
    "An answer that only says it does not know scores 1."
)


class GroundingCheck(BaseGuardrail):
    type = "grounding_check"
    label = "Grounding check"
    description = "Asks the model to judge whether a RAG answer is supported by the passages it retrieved."
    stages = (POST,)
    actions = ("warn", "block")
    fields = [
        Field(
            key="threshold",
            label="Minimum supported share",
            type="number",
            default=0.7,
            help="Between 0 and 1. Answers scoring below this are flagged.",
        ),
    ]

    def check(self, stage: str, payload: dict[str, Any], ctx: GuardrailContext) -> Verdict:
        sources = payload.get("sources")
        answer = str(payload.get("text") or "")
        if not isinstance(sources, list):
            raise GuardrailError("this rail needs a node that returns sources, such as the RAG agent")
        if not sources or not answer.strip():
            return Verdict(details={"score": None, "note": "nothing to verify"})

        passages = "\n".join(f"[{number}] {source.get('content', '')}" for number, source in enumerate(sources, start=1))
        result = ctx.llm.generate(
            f"Source passages:\n{passages}\n\nAnswer to check:\n{answer}",
            system=_JUDGE_SYSTEM,
            temperature=0.0,
            json_mode=True,
        )
        ctx.usage.add(result.prompt_tokens, result.completion_tokens)
        try:
            verdict = parse_json_text(result.text)
            score = float(verdict["score"])
        except (ValueError, KeyError, TypeError) as exc:
            raise GuardrailError("the judge model did not return a usable score") from exc

        threshold = float(self.config.get("threshold") or 0.7)
        details = {"score": round(score, 2), "unsupported_claims": verdict.get("unsupported_claims") or []}
        if score < threshold:
            return Verdict(
                violation=f"Answer is only {score:.0%} supported by the retrieved passages (minimum {threshold:.0%})",
                details=details,
            )
        return Verdict(details=details)
