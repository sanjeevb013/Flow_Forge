from collections.abc import Callable
from typing import Any


def collect_strings(value: Any) -> list[str]:
    """Gather every string nested anywhere inside a JSON-like value."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [text for item in value.values() for text in collect_strings(item)]
    if isinstance(value, list):
        return [text for item in value for text in collect_strings(item)]
    return []


def map_strings(value: Any, transform: Callable[[str], str]) -> Any:
    """Return a copy of a JSON-like value with every nested string passed through `transform`."""
    if isinstance(value, str):
        return transform(value)
    if isinstance(value, dict):
        return {key: map_strings(item, transform) for key, item in value.items()}
    if isinstance(value, list):
        return [map_strings(item, transform) for item in value]
    return value
