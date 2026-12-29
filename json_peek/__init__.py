"""json-peek: lightweight zero-dependency CLI for inspecting JSON data."""

from .core import (
    QueryError,
    format_json,
    parse_path,
    query_value,
    summarize_structure,
    validate_json_text,
)

__version__ = "0.1.0"
__all__ = [
    "QueryError",
    "__version__",
    "format_json",
    "parse_path",
    "query_value",
    "summarize_structure",
    "validate_json_text",
]
