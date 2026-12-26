from app.llm.base import LLMClient, LLMResult
from app.rag.retriever import RetrievedChunk

DEFAULT_SYSTEM_PROMPT = (
    "You answer questions using only the numbered context passages provided. "
    "Cite the passages you rely on like [1] or [2]. "
    "If the context does not contain the answer, say you do not know instead of guessing."
)

NO_CONTEXT_ANSWER = "I could not find anything in the knowledge base that answers this question."


def format_context(chunks: list[RetrievedChunk]) -> str:
    return "\n".join(f"[{number}] {chunk.content}" for number, chunk in enumerate(chunks, start=1))


def answer_question(
    llm: LLMClient, question: str, chunks: list[RetrievedChunk], system_prompt: str | None = None
) -> LLMResult:
    """Ask the model to answer strictly from the retrieved passages."""
    if not chunks:
        return LLMResult(text=NO_CONTEXT_ANSWER)
    prompt = f"Context:\n{format_context(chunks)}\n\nQuestion: {question}\n\nAnswer:"
    return llm.generate(prompt, system=system_prompt or DEFAULT_SYSTEM_PROMPT, temperature=0.2)
