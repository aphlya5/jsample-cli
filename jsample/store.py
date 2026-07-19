"""SQLite cache for JSONL scan summaries."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    path TEXT PRIMARY KEY,
    size_bytes INTEGER NOT NULL,
    line_count INTEGER NOT NULL,
    label_tally TEXT NOT NULL
);
"""


class ScanStore:
    """Key/value store mapping a dataset path to its last scan summary."""

    def __init__(self, db_path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path)
        self._conn.executescript(SCHEMA)

    def close(self):
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    def get(self, path):
        row = self._conn.execute(
            "SELECT size_bytes, line_count, label_tally FROM scans WHERE path = ?",
            (str(path),),
        ).fetchone()
        if row is None:
            return None
        size_bytes, line_count, tally = row
        return {
            "size_bytes": size_bytes,
            "line_count": line_count,
            "label_tally": json.loads(tally),
        }

    def put(self, path, size_bytes, line_count, label_tally):
        self._conn.execute(
            "INSERT INTO scans (path, size_bytes, line_count, label_tally) "
            "VALUES (?, ?, ?, ?) "
            "ON CONFLICT(path) DO UPDATE SET "
            "size_bytes = excluded.size_bytes, "
            "line_count = excluded.line_count, "
            "label_tally = excluded.label_tally",
            (str(path), size_bytes, line_count, json.dumps(label_tally, sort_keys=True)),
        )
        self._conn.commit()
