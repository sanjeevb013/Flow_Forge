from datetime import datetime, timezone
from typing import Any

from app.rag.retriever import retrieve
from app.tools.base import Tool, ToolContext


def _current_datetime(args: dict[str, Any], ctx: ToolContext) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    return {"utc": now.isoformat(timespec="seconds"), "weekday": now.strftime("%A"), "date": now.strftime("%d %B %Y")}


def _text_stats(args: dict[str, Any], ctx: ToolContext) -> dict[str, Any]:
    text = str(args.get("text") or "")
    words = text.split()
    sentences = [part for part in text.replace("!", ".").replace("?", ".").split(".") if part.strip()]
    return {"characters": len(text), "words": len(words), "sentences": len(sentences)}


def _knowledge_search(args: dict[str, Any], ctx: ToolContext) -> dict[str, Any]:
    if not ctx.knowledge_base_id:
        return {"error": "No knowledge base is selected on this agent node."}
    chunks = retrieve(ctx.db, ctx.llm, ctx.knowledge_base_id, str(args.get("query") or ""), top_k=3)
    return {"results": [{"document": chunk.document, "content": chunk.content} for chunk in chunks]}


current_datetime = Tool(
    name="current_datetime",
    label="Current date and time",
    description="Get the current date, weekday and time in UTC.",
    parameters={"type": "object", "properties": {}},
    handler=_current_datetime,
)

text_stats = Tool(
    name="text_stats",
    label="Text statistics",
    description="Count the characters, words and sentences in a piece of text.",
    parameters={
        "type": "object",
        "properties": {"text": {"type": "string", "description": "The text to measure"}},
        "required": ["text"],
    },
    handler=_text_stats,
)

knowledge_search = Tool(
    name="knowledge_search",
    label="Knowledge base search",
    description="Search the knowledge base attached to this agent and return the most relevant passages.",
    parameters={
        "type": "object",
        "properties": {"query": {"type": "string", "description": "What to look for"}},
        "required": ["query"],
    },
    handler=_knowledge_search,
)
