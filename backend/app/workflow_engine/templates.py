import re
from typing import Any, Dict

TEMPLATE_PATTERN = re.compile(r"\{\{\s*([a-zA-Z0-9_.\-]+)\s*\}\}")


def lookup_path(context: Dict[str, Any], path: str) -> Any:
    """Safely resolve dot-notation paths like 'trigger.customer_email' or 'classify.priority'."""
    parts = path.split(".")
    current: Any = context
    for part in parts:
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list) and part.isdigit():
            idx = int(part)
            if 0 <= idx < len(current):
                current = current[idx]
            else:
                return None
        else:
            return None
    return current


def render_template_value(value: Any, context: Dict[str, Any]) -> Any:
    """Recursively replace {{path.to.value}} placeholders using execution context."""
    if isinstance(value, str):
        full_match = TEMPLATE_PATTERN.fullmatch(value.strip())
        if full_match:
            resolved = lookup_path(context, full_match.group(1))
            return resolved if resolved is not None else ""

        def _replace(match: re.Match) -> str:
            resolved = lookup_path(context, match.group(1))
            return "" if resolved is None else str(resolved)

        return TEMPLATE_PATTERN.sub(_replace, value)

    if isinstance(value, dict):
        return {k: render_template_value(v, context) for k, v in value.items()}
    if isinstance(value, list):
        return [render_template_value(item, context) for item in value]
    return value
