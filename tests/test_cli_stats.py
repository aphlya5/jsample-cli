import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from jsample.cli import main


class StatsOnlyTest(unittest.TestCase):
    def _write_source(self, directory):
        path = Path(directory) / "data.jsonl"
        rows = [
            {"text": "a", "label": "pos"},
            {"text": "b", "label": "neg"},
            {"text": "c"},
        ]
        path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
        return path

    def test_stats_only_prints_balance(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = self._write_source(tmp)
            cache = Path(tmp) / "cache.sqlite3"
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main(
                    [
                        str(source),
                        "--n",
                        "2",
                        "--seed",
                        "42",
                        "--stats-only",
                        "--cache",
                        str(cache),
                    ]
                )
            report = buffer.getvalue()
            self.assertEqual(code, 0)
            self.assertIn("sampled  2", report)
            self.assertIn("label    count   share", report)
            self.assertFalse((Path(tmp) / "sample").exists())

    def test_malformed_line_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.jsonl"
            path.write_text("{not json}\n", encoding="utf-8")
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main([str(path), "--n", "1"])
            self.assertEqual(code, 2)
