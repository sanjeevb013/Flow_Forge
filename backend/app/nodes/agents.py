from typing import Any

from app.core.fields import Field
from app.guardrails.rails.output_schema import parse_json_text
from app.nodes.base import BaseNode, RunContext
from app.rag.answer import answer_question
from app.rag.retriever import retrieve
from app.tools.base import ToolContext
from app.tools.registry import TOOLS


class LLMAgentNode(BaseNode):
    type = "llm_agent"
    label = "LLM agent"
    category = "Agents"
    description = "Sends a prompt to the model and returns its reply, optionally as JSON."
    fields = [
        Field(key="system_prompt", label="System prompt", type="textarea", default="", placeholder="You are a helpful assistant."),
        Field(key="prompt", label="Prompt", type="textarea", default="{{input.question}}"),
        Field(key="temperature", label="Temperature", type="number", default=0.3, help="0 is focused, 1 is creative."),
        Field(key="json_output", label="Return JSON", type="boolean", default=False, help="The parsed object is available as {{Node.json.key}}."),
    ]
    outputs = ["text", "json"]

    def run(self, inputs: dict[str, Any], ctx: RunContext) -> dict[str, Any]:
        prompt = str(inputs.get("prompt") or "").strip()
        if not prompt:
            raise ValueError("The prompt is empty. Check that its template variables resolve to a value.")
        json_output = bool(inputs.get("json_output"))
        result = ctx.llm.generate(
            prompt,
            system=str(inputs.get("system_prompt") or "") or None,
            temperature=float(inputs.get("temperature") or 0),
            json_mode=json_output,
        )
        ctx.usage.add(result.prompt_tokens, result.completion_tokens)
        output: dict[str, Any] = {"text": result.text}
        if json_output:
            try:
                output["json"] = parse_json_text(result.text)
            except ValueError:
                ctx.log("The model reply was not valid JSON")
        return output


class RAGAgentNode(BaseNode):
    type = "rag_agent"
    label = "RAG agent"
    category = "Agents"
    description = "Retrieves passages from a knowledge base and answers from them with citations."
    fields = [
        Field(key="knowledge_base_id", label="Knowledge base", type="knowledge_base"),
        Field(key="question", label="Question", type="textarea", default="{{input.question}}"),
        Field(key="top_k", label="Passages to retrieve", type="number", default=4),
        Field(key="system_prompt", label="System prompt", type="textarea", default="", help="Optional. Leave empty for the built-in grounded-answer instructions."),
    ]
    outputs = ["text", "sources"]

    def run(self, inputs: dict[str, Any], ctx: RunContext) -> dict[str, Any]:
        knowledge_base_id = inputs.get("knowledge_base_id")
        question = str(inputs.get("question") or "").strip()
        if not knowledge_base_id:
            raise ValueError("Choose a knowledge base for this node.")
        if not question:
            raise ValueError("The question is empty. Check that its template variables resolve to a value.")

        chunks = retrieve(ctx.db, ctx.llm, knowledge_base_id, question, top_k=int(inputs.get("top_k") or 4))
        ctx.log(f"Retrieved {len(chunks)} passage(s)")
        result = answer_question(ctx.llm, question, chunks, str(inputs.get("system_prompt") or "") or None)
        ctx.usage.add(result.prompt_tokens, result.completion_tokens)
        sources = [
            {"index": number, "document": chunk.document, "content": chunk.content, "score": chunk.score}
            for number, chunk in enumerate(chunks, start=1)
        ]
        return {"text": result.text, "sources": sources}


class ToolAgentNode(BaseNode):
    type = "tool_agent"
    label = "Tool agent"
    category = "Agents"
    description = "An agent that decides which tools to call, reads their results and then answers."
    fields = [
        Field(key="system_prompt", label="Instructions", type="textarea", default="You are a careful assistant. Use the tools when they help, then give a short final answer."),
        Field(key="task", label="Task", type="textarea", default="{{input.question}}"),
        Field(key="tools", label="Tools", type="tools", default=["calculator", "current_datetime"]),
        Field(key="knowledge_base_id", label="Knowledge base", type="knowledge_base", help="Only needed for the knowledge base search tool."),
        Field(key="max_steps", label="Maximum tool rounds", type="number", default=5),
    ]
    outputs = ["text", "tool_calls"]

    def run(self, inputs: dict[str, Any], ctx: RunContext) -> dict[str, Any]:
        task = str(inputs.get("task") or "").strip()
        if not task:
            raise ValueError("The task is empty. Check that its template variables resolve to a value.")
        tools = [TOOLS[name] for name in inputs.get("tools") or [] if name in TOOLS]
        if not tools:
            raise ValueError("Select at least one tool for this agent.")
        tool_ctx = ToolContext(db=ctx.db, llm=ctx.llm, knowledge_base_id=inputs.get("knowledge_base_id") or None)

        def execute(name: str, args: dict[str, Any]) -> dict[str, Any]:
            # Errors go back to the model as data so it can correct itself instead of failing the run.
            try:
                if name not in TOOLS or TOOLS[name] not in tools:
                    raise ValueError(f"tool '{name}' is not available")
                result = TOOLS[name].handler(args, tool_ctx)
            except Exception as exc:
                result = {"error": str(exc)}
            ctx.log(f"Called {name}({args})")
            return result

        result = ctx.llm.run_tools(
            task,
            tools=[tool.to_llm_spec() for tool in tools],
            execute=execute,
            system=str(inputs.get("system_prompt") or "") or None,
            max_steps=max(1, int(inputs.get("max_steps") or 5)),
        )
        ctx.usage.add(result.prompt_tokens, result.completion_tokens)
        return {
            "text": result.text,
            "tool_calls": [{"tool": call.tool, "args": call.args, "result": call.result} for call in result.calls],
        }
