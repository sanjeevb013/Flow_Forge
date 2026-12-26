from app.tools.base import Tool
from app.tools.builtin import current_datetime, knowledge_search, text_stats
from app.tools.calculator import calculator

# To add a tool: build a Tool in this package and list it here.
TOOLS: dict[str, Tool] = {tool.name: tool for tool in (calculator, knowledge_search, current_datetime, text_stats)}


def tool_specs() -> list[dict]:
    return [tool.spec() for tool in TOOLS.values()]
