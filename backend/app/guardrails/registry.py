from app.guardrails.base import BaseGuardrail
from app.guardrails.rails.grounding_check import GroundingCheck
from app.guardrails.rails.output_schema import OutputSchema
from app.guardrails.rails.pii_detector import PIIDetector
from app.guardrails.rails.prompt_injection import PromptInjection

# To add a rail: subclass BaseGuardrail in app/guardrails/rails and list it here.
GUARDRAILS: dict[str, type[BaseGuardrail]] = {
    rail.type: rail for rail in (PromptInjection, PIIDetector, OutputSchema, GroundingCheck)
}


def guardrail_specs() -> list[dict]:
    return [rail.spec() for rail in GUARDRAILS.values()]
