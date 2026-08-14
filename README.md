# jsample-cli

JSONL datasets drift: a file that held 40k rows last month holds 400k today,
and every experiment wants a different slice. This tool takes a seeded sample,
splits it into train/eval, and prints label balance so skew shows up early.

## What it does

- Draws a uniform reservoir sample of `--n` records in one streaming pass.
- Seeds the sample with `--seed` and derives a second seed for the split.
- Writes `train.jsonl` and `eval.jsonl` under `--out-dir` using `--eval-fraction` (default `0.2`).
- Reports per-label counts and shares; records without a `label` key count as `<unlabelled>`.
- Caches the scan summary (size, sampled rows, label tally) in SQLite via `--cache`.

## Usage

    python -m jsample.cli data.jsonl --n 500 --seed 42 --out-dir sample

    source   data.jsonl
    sampled  500
    seed     42
    train    400
    eval     100
    label    count   share
    pos        301   60.2%
    neg        182   36.4%
    <unlabelled> 17   3.4%

`--stats-only` prints that report without writing split files.

## Edge cases

- Blank lines are skipped; malformed JSON exits 2 with the `file:line` position.
- `--n` larger than the input returns every record.
- `--eval-fraction` must be in `[0, 1)`; `0` produces an empty eval file.

## Caveats

- The cache is keyed by path only, so a rewritten dataset reuses its old tally
  until the SQLite file is removed.
- Splits are record-level, not group-level: near-duplicates can straddle the
  boundary.

## Tests

    python -m unittest discover -s tests
