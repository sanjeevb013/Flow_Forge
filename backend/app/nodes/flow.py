from typing import Any

from app.core.fields import Field, options
from app.engine.conditions import OPERATORS, evaluate
from app.nodes.base import BaseNode, RunContext


class StartNode(BaseNode):
    type = "start"
    label = "Start"
    category = "Flow"
    description = "Entry point. Declares the inputs a run asks for."
    fields = [
        Field(
            key="input_fields",
            label="Input fields",
            default="question",
            placeholder="comma separated, e.g. question, customer_name",
            help="Each name becomes a box in the Run dialog and is available as {{input.name}}.",
        ),
    ]
    outputs = ["(each input field)"]

    def text_keys(self) -> list[str]:
        return []

    def run(self, inputs: dict[str, Any], ctx: RunContext) -> dict[str, Any]:
        return dict(ctx.data.get("input") or {})


class ConditionNode(BaseNode):
    type = "condition"
    label = "Condition"
    category = "Flow"
    description = "Compares a value and sends the run down the true or the false branch."
    fields = [
        Field(key="value", label="Value to test", placeholder="{{Classify.json.urgency}}"),
        Field(key="operator", label="Operator", type="select", default="equals", options=options(*OPERATORS)),
        Field(key="compare_to", label="Compare to", default="", placeholder="high"),
    ]
    handles = ["true", "false"]
    outputs = ["result", "branch"]

    def text_keys(self) -> list[str]:
        return []

    def run(self, inputs: dict[str, Any], ctx: RunContext) -> dict[str, Any]:
        value = str(inputs.get("value") or "")
        compare_to = str(inputs.get("compare_to") or "")
        result = evaluate(value, inputs.get("operator") or "equals", compare_to)
        ctx.log(f"'{value}' {inputs.get('operator')} '{compare_to}' is {result}")
        return {"result": result, "branch": "true" if result else "false"}


class TemplateNode(BaseNode):
    type = "template"
    label = "Text template"
    category = "Flow"
    description = "Builds a piece of text from earlier outputs without calling a model."
    fields = [
        Field(
            key="template",
            label="Template",
            type="textarea",
            default="",
            placeholder="Hello {{input.customer_name}},\n\n{{Draft reply.text}}",
        ),
    ]
    outputs = ["text"]

    def run(self, inputs: dict[str, Any], ctx: RunContext) -> dict[str, Any]:
        return {"text": str(inputs.get("template") or "")}


class EndNode(BaseNode):
    type = "end"
    label = "End"
    category = "Flow"
    description = "Marks the final result of the run."
    fields = [
        Field(
            key="result",
            label="Result",
            type="textarea",
            default="",
            placeholder="{{Answer.text}}",
            help="Leave empty to pass through the output of the node before it.",
        ),
    ]
    outputs = ["text"]

    def text_keys(self) -> list[str]:
        return []

    def run(self, inputs: dict[str, Any], ctx: RunContext) -> dict[str, Any]:
        result = str(inputs.get("result") or "")
        if result.strip():
            return {"text": result}
        return dict(ctx.upstream[-1]) if ctx.upstream else {"text": ""}
