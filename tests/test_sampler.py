import json
import tempfile
import unittest
from pathlib import Path

from jsample.cli import label_of, reservoir_sample, split_records, tally, write_jsonl
from jsample.store import ScanStore


class LabelTest(unittest.TestCase):
    def test_missing_label_uses_marker(self):
        self.assertEqual(label_of({"text": "hi"}), "<unlabelled>")

    def test_label_is_stringified(self):
        self.assertEqual(label_of({"label": 3}), "3")


class ReservoirTest(unittest.TestCase):
    def test_same_seed_same_sample(self):
        records = [{"id": i} for i in range(200)]
        self.assertEqual(reservoir_sample(records, 25, 42), reservoir_sample(records, 25, 42))

    def test_sample_size_capped_by_input(self):
        records = [{"id": i} for i in range(5)]
        self.assertEqual(len(reservoir_sample(records, 50, 7)), 5)

    def test_different_seeds_differ(self):
        records = [{"id": i} for i in range(300)]
        self.assertNotEqual(reservoir_sample(records, 20, 1), reservoir_sample(records, 20, 2))


class SplitTest(unittest.TestCase):
    def test_eval_fraction_rounds(self):
        records = [{"id": i} for i in range(100)]
        train, evaluation = split_records(records, 0.2, 42)
        self.assertEqual(len(evaluation), 20)
        self.assertEqual(len(train), 80)

    def test_split_is_deterministic(self):
        records = [{"id": i} for i in range(50)]
        self.assertEqual(split_records(records, 0.3, 9), split_records(records, 0.3, 9))


class TallyTest(unittest.TestCase):
    def test_counts_labels(self):
        records = [{"label": "a"}, {"label": "a"}, {"label": "b"}, {}]
        self.assertEqual(tally(records), {"<unlabelled>": 1, "a": 2, "b": 1})


class WriteJsonlTest(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nested" / "out.jsonl"
            self.assertEqual(write_jsonl(path, [{"b": 2, "a": 1}]), 1)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"a": 1, "b": 2})


class StoreTest(unittest.TestCase):
    def test_put_get_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "cache.sqlite3"
            with ScanStore(db) as store:
                self.assertIsNone(store.get("data.jsonl"))
                store.put("data.jsonl", 120, 3, {"a": 2, "b": 1})
                self.assertEqual(
                    store.get("data.jsonl"),
                    {"size_bytes": 120, "line_count": 3, "label_tally": {"a": 2, "b": 1}},
                )
