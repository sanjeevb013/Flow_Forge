import pytest

from app.engine.conditions import evaluate
from app.engine.templating import render
from app.rag.bm25 import BM25
from app.rag.chunker import split_text
from app.tools.calculator import evaluate as calculate


def test_render_resolves_labels_with_spaces_and_nested_keys():
    data = {"input": {"question": "hi"}, "Classify ticket": {"json": {"urgency": "high"}, "items": ["a", "b"]}}
    assert render("{{input.question}} / {{ Classify ticket.json.urgency }}", data) == "hi / high"
    assert render("{{Classify ticket.items.1}}", data) == "b"
    assert render("[{{missing.value}}]", data) == "[]"


def test_conditions():
    assert evaluate(" High ", "equals", "high")
    assert evaluate("refund please", "contains", "REFUND")
    assert evaluate("10", "greater_than", "9.5")
    assert evaluate("", "is_empty", "")
    with pytest.raises(ValueError):
        evaluate("abc", "less_than", "3")


def test_chunker_respects_size_and_overlaps():
    text = "\n\n".join(f"Paragraph {i}. " + "word " * 60 for i in range(8))
    chunks = split_text(text, chunk_size=500, overlap=80)
    assert len(chunks) > 3
    assert all(len(chunk) <= 600 for chunk in chunks)
    assert split_text("   ") == []


def test_bm25_ranks_matching_document_first():
    scores = BM25(["refund policy for annual plans", "data centre locations", "support hours"]).scores("annual refund")
    assert scores.index(max(scores)) == 0


def test_calculator_is_safe():
    assert calculate("(1299 * 12) * 0.85") == pytest.approx(13249.8)
    assert calculate("sqrt(16) + 2 ** 3") == 12
    for expression in ("__import__('os').system('echo hi')", "open('x')", "9 ** 9999"):
        with pytest.raises(Exception):
            calculate(expression)
