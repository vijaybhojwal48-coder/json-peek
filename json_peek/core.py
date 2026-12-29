"""Core helpers for validating, querying, summarizing, and formatting JSON."""

from __future__ import annotations

import json
import re
from typing import Any, List, Tuple, Union

PathToken = Union[str, int]

_SEGMENT_RE = re.compile(r"([^\.\[\]]+)|\[(-?\d+)\]")


class QueryError(ValueError):
    """Raised when a JSON path expression cannot be parsed or resolved."""


def parse_path(path: str) -> List[PathToken]:
    """Parse a dot/bracket path such as ``users[0].name`` into tokens.

    Supports negative list indices (e.g. ``items[-1]``) and optional
    leading dot or ``$`` root marker (e.g. ``$.users[0].id``).
    """
    cleaned = path.strip()
    if not cleaned or cleaned == "$":
        return []
    if cleaned.startswith("$."):
        cleaned = cleaned[2:]
    elif cleaned.startswith("$["):
        cleaned = cleaned[1:]
    elif cleaned.startswith("."):
        cleaned = cleaned[1:]

    tokens: List[PathToken] = []
    pos = 0
    length = len(cleaned)
    while pos < length:
        if cleaned[pos] == ".":
            pos += 1
            if pos == length or cleaned[pos] == ".":
                raise QueryError(f"Invalid empty segment in path: {path!r}")
            continue
        match = _SEGMENT_RE.match(cleaned, pos)
        if not match:
            raise QueryError(f"Invalid syntax near {cleaned[pos:]!r} in path: {path!r}")
        key, index = match.groups()
        if key is not None:
            tokens.append(key)
        else:
            tokens.append(int(index))
        pos = match.end()

    return tokens


def query_value(data: Any, path: str) -> Any:
    """Resolve ``path`` against parsed JSON ``data``."""
    current = data
    for token in parse_path(path):
        if isinstance(token, int):
            if not isinstance(current, list):
                raise QueryError(
                    f"Cannot index non-list ({type(current).__name__}) with [{token}]"
                )
            try:
                current = current[token]
            except IndexError as exc:
                raise QueryError(
                    f"Index [{token}] out of range for list of length {len(current)}"
                ) from exc
        else:
            if not isinstance(current, dict):
                raise QueryError(
                    f"Cannot access key {token!r} on {type(current).__name__}"
                )
            if token not in current:
                raise QueryError(f"Key {token!r} not found")
            current = current[token]
    return current


def validate_json_text(text: str) -> Tuple[bool, str, Any]:
    """Validate raw JSON text and return ``(ok, message, parsed_or_none)``."""
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        message = f"Invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        return False, message, None
    return True, "Valid JSON", parsed


def format_json(
    data: Any,
    *,
    indent: int = 2,
    sort_keys: bool = False,
    compact: bool = False,
) -> str:
    """Serialize ``data`` into pretty or compact UTF-8 friendly JSON."""
    if compact:
        return json.dumps(data, ensure_ascii=False, sort_keys=sort_keys, separators=(",", ":"))
    return json.dumps(data, ensure_ascii=False, sort_keys=sort_keys, indent=indent)


def _type_label(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "str"
    if isinstance(value, list):
        return f"list[{len(value)}]"
    if isinstance(value, dict):
        return f"object[{len(value)}]"
    return type(value).__name__


def summarize_structure(data: Any, *, max_depth: int = 3, max_items: int = 12) -> str:
    """Return a readable outline describing JSON types, keys, and lengths."""
    lines: List[str] = []

    def _walk(value: Any, prefix: str, depth: int) -> None:
        label = _type_label(value)
        if prefix:
            lines.append(f"{prefix}: {label}")
        else:
            lines.append(f"root: {label}")

        if depth >= max_depth:
            return

        if isinstance(value, dict):
            keys = list(value.keys())
            for key in keys[:max_items]:
                child_prefix = f"{prefix}.{key}" if prefix else key
                _walk(value[key], child_prefix, depth + 1)
            remaining = len(keys) - max_items
            if remaining > 0:
                lines.append(f"{prefix + '.' if prefix else ''}... ({remaining} more keys)")
        elif isinstance(value, list) and value:
            _walk(value[0], f"{prefix}[0]", depth + 1)

    _walk(data, "", 0)
    return "\n".join(lines)
