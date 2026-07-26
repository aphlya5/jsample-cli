"""Sample, split, and report on JSONL datasets with a fixed seed."""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

from jsample.store import ScanStore

UNLABELLED = "<unlabelled>"


def label_of(record):
    """Return the record label as a string, or the unlabelled marker."""
    label = record.get("label")
    if label is None:
        return UNLABELLED
    return str(label)


def read_records(path):
    """Yield parsed records from a JSONL file, skipping blank lines."""
    with Path(path).open("r", encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{number}: {exc.msg}") from exc


def reservoir_sample(records, n, seed):
    """Return a uniform sample of at most n records using one pass."""
    rng = random.Random(seed)
    reservoir = []
    for index, record in enumerate(records):
        if index < n:
            reservoir.append(record)
            continue
        slot = rng.randrange(index + 1)
        if slot < n:
            reservoir[slot] = record
    return reservoir


def tally(records):
    """Count records per label, sorted by label name."""
    counts = {}
    for record in records:
        key = label_of(record)
        counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


def split_records(records, eval_fraction, seed):
    """Shuffle with a derived seed and cut a train/eval pair."""
    rng = random.Random(seed ^ 0x5F3759DF)
    shuffled = list(records)
    rng.shuffle(shuffled)
    cut = int(round(len(shuffled) * eval_fraction))
    return shuffled[cut:], shuffled[:cut]


def write_jsonl(path, records):
    """Write records as JSONL and return how many were written."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
    return len(records)


def format_report(source, seed, sampled, split_sizes, counts):
    """Render the plain-text summary printed after every run."""
    lines = [
        f"source   {source}",
        f"sampled  {sampled}",
        f"seed     {seed}",
    ]
    if split_sizes is not None:
        lines.append(f"train    {split_sizes[0]}")
        lines.append(f"eval     {split_sizes[1]}")
    lines.append("label    count   share")
    total = sum(counts.values())
    for label, count in counts.items():
        share = count / total if total else 0.0
        lines.append(f"{label:<16} {count:>6}  {share:6.1%}")
    return "\n".join(lines)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="jsample",
        description="Sample a JSONL dataset with a fixed seed and report label balance.",
    )
    parser.add_argument("source", help="path to the JSONL dataset")
    parser.add_argument("--n", type=int, default=500, help="sample size (default 500)")
    parser.add_argument("--seed", type=int, default=0, help="sampling seed (default 0)")
    parser.add_argument(
        "--eval-fraction",
        type=float,
        default=0.2,
        help="share of the sample held out for eval (default 0.2)",
    )
    parser.add_argument("--out-dir", type=Path, default=Path("sample"))
    parser.add_argument("--cache", type=Path, default=Path(".jsample-cache.sqlite3"))
    parser.add_argument(
        "--stats-only",
        action="store_true",
        help="print the balance report without writing split files",
    )
    return parser


def run(args):
    if args.n < 0:
        raise SystemExit("--n must be zero or greater")
    if not 0.0 <= args.eval_fraction < 1.0:
        raise SystemExit("--eval-fraction must be in [0, 1)")
    source = Path(args.source)
    if not source.is_file():
        raise SystemExit(f"source not found: {source}")
    sample = reservoir_sample(read_records(source), args.n, args.seed)
    counts = tally(sample)
    if args.stats_only:
        print(format_report(source, args.seed, len(sample), None, counts))
        return 0
    train, evaluation = split_records(sample, args.eval_fraction, args.seed)
    write_jsonl(args.out_dir / "train.jsonl", train)
    write_jsonl(args.out_dir / "eval.jsonl", evaluation)
    with ScanStore(args.cache) as store:
        store.put(source, source.stat().st_size, len(sample), counts)
    sizes = (len(train), len(evaluation))
    print(format_report(source, args.seed, len(sample), sizes, counts))
    return 0


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return run(args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
