from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Field:
    """One configurable setting; the UI renders its form straight from this description."""

    key: str
    label: str
    # text | textarea | number | boolean | select | multiselect | knowledge_base | tools
    type: str = "text"
    default: Any = None
    options: list[dict[str, str]] = field(default_factory=list)
    help: str = ""
    placeholder: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def options(*values: str) -> list[dict[str, str]]:
    """Build select options whose labels are the values written as plain words."""
    return [{"value": value, "label": value.replace("_", " ").capitalize()} for value in values]
