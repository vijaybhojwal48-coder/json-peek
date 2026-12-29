"""Unit tests for json-peek."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from json_peek.cli import main
from json_peek.core import (
    QueryError,
    parse_path,
    query_value,
    summarize_structure,
    validate_json_text,
)


class CoreTests(unittest.TestCase):
    def test_parse_path_variants(self) -> None:
        self.assertEqual(parse_path(""), [])
        self.assertEqual(parse_path("$"), [])
        self.assertEqual(parse_path("users[0].name"), ["users", 0, "name"])
        self.assertEqual(parse_path("$.users[-1].id"), ["users", -1, "id"])
        self.assertEqual(parse_path("[0][1]"), [0, 1])

    def test_parse_path_rejects_invalid(self) -> None:
        with self.assertRaises(QueryError):
            parse_path("users..name")
        with self.assertRaises(QueryError):
            parse_path("users[abc]")

    def test_query_value(self) -> None:
        sample = {"users": [{"name": "Asha"}, {"name": "Rohan"}], "active": True}
        self.assertEqual(query_value(sample, "users[0].name"), "Asha")
        self.assertEqual(query_value(sample, "users[-1].name"), "Rohan")
        self.assertTrue(query_value(sample, "$.active"))

        with self.assertRaises(QueryError):
            query_value(sample, "users[5]")
        with self.assertRaises(QueryError):
            query_value(sample, "missing.key")

    def test_validate_json_text(self) -> None:
        ok, msg, parsed = validate_json_text('{"a": 1}')
        self.assertTrue(ok)
        self.assertEqual(msg, "Valid JSON")
        self.assertEqual(parsed, {"a": 1})

        ok, msg, parsed = validate_json_text("{bad}")
        self.assertFalse(ok)
        self.assertIn("Invalid JSON", msg)
        self.assertIsNone(parsed)

    def test_summarize_structure(self) -> None:
        sample = {"items": [{"id": 1, "label": "ok"}], "count": 1}
        summary = summarize_structure(sample, max_depth=3)
        self.assertIn("root: object[2]", summary)
        self.assertIn("items: list[1]", summary)
        self.assertIn("items[0].id: int", summary)


class CliTests(unittest.TestCase):
    def _run(self, argv: list[str], stdin_text: str = "") -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        code = main(argv, stdin=io.StringIO(stdin_text), stdout=out, stderr=err)
        return code, out.getvalue(), err.getvalue()

    def test_validate_stdin(self) -> None:
        code, out, err = self._run(["validate"], '{"ok": true}')
        self.assertEqual(code, 0)
        self.assertIn("Valid JSON", out)
        self.assertEqual(err, "")

        code, out, err = self._run(["validate"], "{oops")
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("Invalid JSON", err)

    def test_format_compact_and_sort(self) -> None:
        code, out, _ = self._run(["format", "--compact", "--sort-keys"], '{"b": 2, "a": 1}')
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), '{"a":1,"b":2}')

    def test_get_raw_string(self) -> None:
        payload = json.dumps({"app": {"name": "json-peek"}})
        code, out, _ = self._run(["get", "app.name", "--raw"], payload)
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "json-peek")

    def test_get_from_file_and_missing_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample_path = Path(tmp) / "sample.json"
            sample_path.write_text('{"meta": {"count": 42}}', encoding="utf-8")
            code, out, _ = self._run(["get", "meta.count", str(sample_path)])
            self.assertEqual(code, 0)
            self.assertEqual(out.strip(), "42")

            missing_path = Path(tmp) / "missing.json"
            code, _, err = self._run(["validate", str(missing_path)])
            self.assertEqual(code, 2)
            self.assertIn("Error reading", err)


if __name__ == "__main__":
    unittest.main()
