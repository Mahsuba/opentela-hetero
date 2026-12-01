# Reproduction runs (Week 8 Day 3)

Two H1 runs on the `mixed_gpu` cluster, made on 2026-12-01 from fresh
clones of both repositories (OpenTela branch `hetero/capability-fields` at
`2618290`, workspace at `b74c978`), with a program built from the fresh
clone (sha256 `3eaab426c679fb85`).

- `h1-mixed_gpu-off/`: mode off (ETH routing). 48 wrong placements of 80.
- `h1-mixed_gpu-strict/`: mode strict (our filter). 0 wrong placements,
  0 false refusals.

Week 7 gave 48 to 52 and 0 for the same settings. The exact commands are
in `report/evaluation.md`, section 8. The files are the same kind as in
`results/raw/baseline/` (see its README).

`analysis/analyze.py` does not read this folder, so the Week 7 numbers in
`analysis/` stay exactly as they were. Check the files with
`sh experiments/check-raw.sh results/raw/repro`.
