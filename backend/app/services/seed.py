from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import BASE_DIR
from app.models import Guardrail, KnowledgeBase, Workflow, WorkflowEdge, WorkflowNode
from app.models.common import new_id
from app.services.knowledge_service import add_document

SAMPLE_DOCUMENT = BASE_DIR / "sample_data" / "lumen_desk_handbook.md"

_COLUMN = 250


def seed_demo_data(db: Session) -> None:
    """Create a sample knowledge base and three demo workflows the first time the app starts."""
    if db.scalar(select(func.count(Workflow.id))):
        return

    knowledge_base = KnowledgeBase(
        name="Lumen Desk Handbook",
        description="Sample handbook for a fictional help-desk product: pricing, refunds, support hours, security.",
    )
    db.add(knowledge_base)
    db.commit()
    if SAMPLE_DOCUMENT.exists():
        add_document(db, knowledge_base.id, SAMPLE_DOCUMENT.name, SAMPLE_DOCUMENT.read_bytes())

    db.add_all(
        [
            _support_assistant(knowledge_base.id),
            _ticket_triage(knowledge_base.id),
            _research_agent(knowledge_base.id),
            email_autopilot(knowledge_base.id),
        ]
    )
    db.commit()


def _node(kind: str, label: str, column: int, row: float = 0, config: dict[str, Any] | None = None, rails: list[Guardrail] | None = None) -> WorkflowNode:
    return WorkflowNode(
        id=new_id(),
        type=kind,
        label=label,
        config=config or {},
        position_x=80 + column * _COLUMN,
        position_y=220 + row * 170,
        guardrails=rails or [],
    )


def _edge(source: WorkflowNode, target: WorkflowNode, handle: str | None = None) -> WorkflowEdge:
    return WorkflowEdge(id=new_id(), source_node_id=source.id, target_node_id=target.id, source_handle=handle)


def _rail(kind: str, action: str, position: int, config: dict[str, Any] | None = None) -> Guardrail:
    return Guardrail(type=kind, action=action, config=config or {}, position=position)


def _support_assistant(knowledge_base_id: str) -> Workflow:
    start = _node("start", "Start", 0, config={"input_fields": "question"})
    answer = _node(
        "rag_agent",
        "Answer from handbook",
        1,
        config={"knowledge_base_id": knowledge_base_id, "question": "{{input.question}}", "top_k": 4},
        rails=[
            _rail("prompt_injection", "block", 0),
            _rail("pii_detector", "redact", 1, {"entities": ["email", "phone", "credit_card", "ssn"], "apply_to": "both"}),
            _rail("grounding_check", "warn", 2, {"threshold": 0.7}),
        ],
    )
    end = _node("end", "End", 2, config={"result": "{{Answer from handbook.text}}"})
    return Workflow(
        name="Support assistant (RAG + guardrails)",
        description="Answers customer questions from the handbook. Blocks prompt injection, masks personal data and checks the answer is grounded in the retrieved passages.",
        nodes=[start, answer, end],
        edges=[_edge(start, answer), _edge(answer, end)],
    )


def _ticket_triage(knowledge_base_id: str) -> Workflow:
    start = _node("start", "Start", 0, config={"input_fields": "message"})
    classify = _node(
        "llm_agent",
        "Classify ticket",
        1,
        config={
            "system_prompt": "You triage support tickets for a help-desk product.",
            "prompt": (
                "Classify this customer message.\n\n"
                "Message: {{input.message}}\n\n"
                'Return JSON with exactly these keys: "category" (billing, technical, account or other), '
                '"urgency" (high or normal) and "summary" (one sentence). '
                "Urgency is high for outages, possible data exposure or double charges."
            ),
            "temperature": 0,
            "json_output": True,
        },
        rails=[
            _rail("pii_detector", "redact", 0, {"entities": ["email", "phone", "credit_card", "ssn"], "apply_to": "input"}),
            _rail("output_schema", "block", 1, {"required_keys": "category, urgency, summary"}),
        ],
    )
    is_urgent = _node(
        "condition",
        "Is urgent?",
        2,
        config={"value": "{{Classify ticket.json.urgency}}", "operator": "equals", "compare_to": "high"},
    )
    escalate = _node(
        "llm_agent",
        "Escalation note",
        3,
        row=-0.6,
        config={
            "system_prompt": "You write short internal escalation notes for a Tier 2 support team.",
            "prompt": (
                "Write a three-line escalation note.\n\n"
                "Category: {{Classify ticket.json.category}}\n"
                "Summary: {{Classify ticket.json.summary}}\n"
                "Customer message: {{input.message}}"
            ),
            "temperature": 0.2,
        },
    )
    reply = _node(
        "rag_agent",
        "Draft reply",
        3,
        row=0.6,
        config={"knowledge_base_id": knowledge_base_id, "question": "{{input.message}}", "top_k": 3},
        rails=[_rail("grounding_check", "warn", 0, {"threshold": 0.7})],
    )
    urgent_end = _node("end", "Escalated", 4, row=-0.6, config={"result": "ESCALATED TO TIER 2\n\n{{Escalation note.text}}"})
    reply_end = _node("end", "Replied", 4, row=0.6, config={"result": "{{Draft reply.text}}"})
    return Workflow(
        name="Ticket triage (LLM + branching)",
        description="Classifies a ticket as JSON, then branches: urgent tickets get an escalation note, the rest get a reply drafted from the handbook.",
        nodes=[start, classify, is_urgent, escalate, reply, urgent_end, reply_end],
        edges=[
            _edge(start, classify),
            _edge(classify, is_urgent),
            _edge(is_urgent, escalate, "true"),
            _edge(is_urgent, reply, "false"),
            _edge(escalate, urgent_end),
            _edge(reply, reply_end),
        ],
    )


def _research_agent(knowledge_base_id: str) -> Workflow:
    start = _node("start", "Start", 0, config={"input_fields": "question"})
    agent = _node(
        "tool_agent",
        "Pricing analyst",
        1,
        config={
            "system_prompt": (
                "You are a pricing analyst for Lumen Desk. Look facts up with the knowledge base search tool "
                "and do every calculation with the calculator tool. Show the numbers you used, then give a short answer."
            ),
            "task": "{{input.question}}",
            "tools": ["knowledge_search", "calculator", "current_datetime"],
            "knowledge_base_id": knowledge_base_id,
            "max_steps": 6,
        },
        rails=[_rail("prompt_injection", "block", 0)],
    )
    end = _node("end", "End", 2, config={"result": "{{Pricing analyst.text}}"})
    return Workflow(
        name="Pricing analyst (tool-calling agent)",
        description="An agent that searches the handbook and uses a calculator to answer pricing questions, deciding for itself which tools to call.",
        nodes=[start, agent, end],
        edges=[_edge(start, agent), _edge(agent, end)],
    )


SHOWCASE_NAME = "Customer email autopilot (showcase)"


def email_autopilot(knowledge_base_id: str) -> Workflow:
    """One workflow that uses every building block: JSON triage, branching, tools, RAG, guardrails and a template."""
    pii = {"entities": ["email", "phone", "credit_card", "ssn"], "apply_to": "input"}
    start = _node("start", "Start", 0, config={"input_fields": "customer_name, message"})
    understand = _node(
        "llm_agent",
        "Understand request",
        1,
        config={
            "system_prompt": "You triage incoming customer emails for Lumen Desk, a help-desk product.",
            "prompt": (
                "Read this customer email.\n\n"
                "Email: {{input.message}}\n\n"
                'Return JSON with exactly these keys: "topic" (pricing, refund, security, support or other), '
                '"needs_calculation" (yes or no) and "summary" (one sentence). '
                "needs_calculation is yes only when the customer asks for an amount of money that has to be "
                "worked out, such as a total price, a discount or a refund."
            ),
            "temperature": 0,
            "json_output": True,
        },
        rails=[
            _rail("prompt_injection", "block", 0),
            _rail("pii_detector", "redact", 1, pii),
            _rail("output_schema", "block", 2, {"required_keys": "topic, needs_calculation, summary"}),
        ],
    )
    needs_math = _node(
        "condition",
        "Needs a calculation?",
        2,
        config={"value": "{{Understand request.json.needs_calculation}}", "operator": "equals", "compare_to": "yes"},
    )
    numbers = _node(
        "tool_agent",
        "Work out the numbers",
        3,
        row=-0.6,
        config={
            "system_prompt": (
                "You are a billing specialist for Lumen Desk. Look up prices and policies with the knowledge base "
                "search tool and do every calculation with the calculator tool, never in your head. "
                "Write only the body of an email reply: show the numbers you used step by step, then state the "
                "final amount. Do not add a greeting or a sign-off."
            ),
            "task": "{{input.message}}",
            "tools": ["knowledge_search", "calculator", "current_datetime"],
            "knowledge_base_id": knowledge_base_id,
            "max_steps": 6,
        },
        rails=[_rail("pii_detector", "redact", 0, pii)],
    )
    answer = _node(
        "rag_agent",
        "Answer from handbook",
        3,
        row=0.6,
        config={"knowledge_base_id": knowledge_base_id, "question": "{{input.message}}", "top_k": 4},
        rails=[
            _rail("pii_detector", "redact", 0, pii),
            _rail("grounding_check", "warn", 1, {"threshold": 0.7}),
        ],
    )
    compose = _node(
        "template",
        "Compose email",
        4,
        config={
            "template": (
                "Hi {{input.customer_name}},\n\n"
                "Thank you for contacting Lumen Desk.\n\n"
                # Only one branch runs; the other placeholder renders as empty text.
                "{{Work out the numbers.text}}{{Answer from handbook.text}}\n\n"
                "Best regards,\n"
                "Lumen Desk Support"
            )
        },
    )
    end = _node("end", "End", 5, config={"result": "{{Compose email.text}}"})
    return Workflow(
        name=SHOWCASE_NAME,
        description=(
            "Reads a customer email, masks personal data, blocks prompt injection, then routes it: money questions go to "
            "a tool-calling agent with a calculator, everything else is answered from the handbook with citations. "
            "The result is a ready-to-send reply."
        ),
        nodes=[start, understand, needs_math, numbers, answer, compose, end],
        edges=[
            _edge(start, understand),
            _edge(understand, needs_math),
            _edge(needs_math, numbers, "true"),
            _edge(needs_math, answer, "false"),
            _edge(numbers, compose),
            _edge(answer, compose),
            _edge(compose, end),
        ],
    )
