import ast
import math
import operator
from typing import Any

from app.tools.base import Tool, ToolContext

_BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FUNCTIONS = {"sqrt": math.sqrt, "abs": abs, "round": round, "min": min, "max": max, "log": math.log}
_CONSTANTS = {"pi": math.pi, "e": math.e}


def evaluate(expression: str) -> float:
    """Evaluate arithmetic by walking the syntax tree, so no arbitrary code can run."""
    return _eval(ast.parse(expression.strip(), mode="eval").body)


def _eval(node: ast.AST) -> Any:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 200:
            raise ValueError("exponent is too large")
        return _BINARY[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        return _UNARY[type(node.op)](_eval(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCTIONS and not node.keywords:
        return _FUNCTIONS[node.func.id](*[_eval(argument) for argument in node.args])
    if isinstance(node, ast.Name) and node.id in _CONSTANTS:
        return _CONSTANTS[node.id]
    raise ValueError("only numbers, + - * / // % ** and sqrt, abs, round, min, max, log are allowed")


def _run(args: dict[str, Any], ctx: ToolContext) -> dict[str, Any]:
    expression = str(args.get("expression") or "")
    return {"expression": expression, "result": evaluate(expression)}


calculator = Tool(
    name="calculator",
    label="Calculator",
    description="Evaluate an arithmetic expression exactly. Use it for any maths instead of working it out yourself.",
    parameters={
        "type": "object",
        "properties": {"expression": {"type": "string", "description": "For example: (1299 * 12) * 0.85"}},
        "required": ["expression"],
    },
    handler=_run,
)
