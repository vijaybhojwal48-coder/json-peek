"""Command-line interface for json-peek."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence, TextIO

from . import __version__
from .core import (
    QueryError,
    format_json,
    query_value,
    summarize_structure,
    validate_json_text,
)


def _read_input(source: str, stdin: TextIO) -> str:
    if source == "-":
        return stdin.read()
    path = Path(source)
    return path.read_text(encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="json-peek",
        description="Inspect, query, validate, and format JSON files or stdin.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_p = subparsers.add_parser("validate", help="Validate JSON syntax.")
    validate_p.add_argument("source", nargs="?", default="-", help="JSON file path or '-' for stdin.")

    format_p = subparsers.add_parser("format", help="Pretty-print or minify JSON.")
    format_p.add_argument("source", nargs="?", default="-", help="JSON file path or '-' for stdin.")
    format_p.add_argument("--indent", type=int, default=2, help="Indentation spaces (default: 2).")
    format_p.add_argument("--sort-keys", action="store_true", help="Sort object keys alphabetically.")
    format_p.add_argument("--compact", action="store_true", help="Output minified single-line JSON.")

    get_p = subparsers.add_parser("get", help="Extract a value by dot/bracket path.")
    get_p.add_argument("path", help="Path expression, e.g. users[0].email or $.meta.count.")
    get_p.add_argument("source", nargs="?", default="-", help="JSON file path or '-' for stdin.")
    get_p.add_argument("--raw", action="store_true", help="Print string values without JSON quotes.")

    summary_p = subparsers.add_parser("summary", help="Print a structural overview of JSON data.")
    summary_p.add_argument("source", nargs="?", default="-", help="JSON file path or '-' for stdin.")
    summary_p.add_argument("--depth", type=int, default=3, help="Maximum nesting depth (default: 3).")
    summary_p.add_argument(
        "--max-keys",
        type=int,
        default=12,
        help="Maximum keys shown per object (default: 12).",
    )

    return parser


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    stdin: Optional[TextIO] = None,
    stdout: Optional[TextIO] = None,
    stderr: Optional[TextIO] = None,
) -> int:
    in_stream = stdin if stdin is not None else sys.stdin
    out_stream = stdout if stdout is not None else sys.stdout
    err_stream = stderr if stderr is not None else sys.stderr

    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        raw_text = _read_input(args.source, in_stream)
    except OSError as exc:
        print(f"Error reading {args.source}: {exc}", file=err_stream)
        return 2

    ok, message, data = validate_json_text(raw_text)
    if args.command == "validate":
        stream = out_stream if ok else err_stream
        print(message, file=stream)
        return 0 if ok else 1

    if not ok:
        print(message, file=err_stream)
        return 1

    if args.command == "format":
        print(
            format_json(
                data,
                indent=args.indent,
                sort_keys=args.sort_keys,
                compact=args.compact,
            ),
            file=out_stream,
        )
        return 0

    if args.command == "get":
        try:
            value = query_value(data, args.path)
        except QueryError as exc:
            print(f"Query error: {exc}", file=err_stream)
            return 1
        if args.raw and isinstance(value, str):
            print(value, file=out_stream)
        else:
            print(format_json(value, indent=2), file=out_stream)
        return 0

    if args.command == "summary":
        print(
            summarize_structure(data, max_depth=args.depth, max_items=args.max_keys),
            file=out_stream,
        )
        return 0

    return 2
