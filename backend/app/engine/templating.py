import json
import re
from typing import Any

_PLACEHOLDER = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")
_MISSING = object()


def resolve_path(path: str, data: dict[str, Any]) -> Any:
    """Look up `Node Label.key.subkey` in the run data; labels may contain spaces and dots."""
    for key in sorted(data, key=len, reverse=True):
        if path == key:
            return data[key]
        if path.startswith(f"{key}."):
            return _walk(data[key], path[len(key) + 1 :])
    return _MISSING


def _walk(value: Any, remainder: str) -> Any:
    for part in remainder.split("."):
        if isinstance(value, dict) and part in value:
            value = value[part]
        elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
            value = value[int(part)]
        else:
            return _MISSING
    return value


def _to_text(value: Any) -> str:
    if value is _MISSING or value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, indent=2)
    return str(value)


def render(template: str, data: dict[str, Any]) -> str:
    """Replace every `{{ path }}` with its value from the run data; unknown paths become empty."""
    return _PLACEHOLDER.sub(lambda match: _to_text(resolve_path(match.group(1), data)), template)


def render_deep(value: Any, data: dict[str, Any]) -> Any:
    """Render templates in every string nested inside a JSON-like value."""
    if isinstance(value, str):
        return render(value, data)
    if isinstance(value, dict):
        return {key: render_deep(item, data) for key, item in value.items()}
    if isinstance(value, list):
        return [render_deep(item, data) for item in value]
    return value
