OPERATORS = (
    "equals",
    "not_equals",
    "contains",
    "not_contains",
    "greater_than",
    "less_than",
    "is_empty",
    "is_not_empty",
)


def evaluate(left: str, operator: str, right: str) -> bool:
    """Compare two rendered values; text comparisons ignore case and surrounding spaces."""
    a, b = str(left).strip(), str(right).strip()
    if operator == "is_empty":
        return a == ""
    if operator == "is_not_empty":
        return a != ""
    if operator in ("greater_than", "less_than"):
        try:
            x, y = float(a), float(b)
        except ValueError as exc:
            raise ValueError(f"'{operator}' needs numbers, got '{a}' and '{b}'") from exc
        return x > y if operator == "greater_than" else x < y

    a, b = a.lower(), b.lower()
    if operator == "equals":
        return a == b
    if operator == "not_equals":
        return a != b
    if operator == "contains":
        return b in a
    if operator == "not_contains":
        return b not in a
    raise ValueError(f"Unknown operator '{operator}'")
