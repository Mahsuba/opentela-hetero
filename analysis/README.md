# Week 7 analysis: from raw runs to numbers and figures

Nothing in this folder or in `figures/` is typed by hand. Two scripts make
all of it from the saved raw runs:

```
results/raw/  ->  analysis/analyze.py  ->  analysis/*.csv + summary.txt
                                            ->  analysis/figures.py  ->  figures/*.svg
```

To make everything again, from the repo root:

```
python3 analysis/analyze.py && python3 analysis/figures.py
git status --short analysis figures
```

If the second command prints nothing, the files in the repo are exactly what
the scripts make from the raw data.

## What each file is

- `h1-runs.csv`: one row per H1 run (Day 4 off, Day 5 strict, Day 5 control).
  Wrong placements, false refusals, tries nobody can run, chance.
- `h1-details.csv`: for strict, which hardware detail made a node unfit.
  "steered" = another node fitted, so the job went there instead.
  "nobody_fit" = no node fitted, so the reply was 503.
- `h2-runs.csv`: one row per H2 run. Jobs finished (200), jobs with no room
  (507), where they were sent, and the most any picker could finish.
- `time-per-request.csv`: median and p90 time per request with needs, as the
  sender measured it.
- `cost.csv`: filter time (Go benchmark), nvidia-smi reading time, extra time
  per request, bytes our fields add to a node record.
- `summary.txt`: the numbers above, checked against the "Wrong if" rules in
  `experiments/hypotheses.md`.

Every row says which raw folder it came from. In the figures, one dot is one
run or one table row; hovering a dot (open the .svg in a browser) shows its
value and its raw folder.

## How "wrong" is decided

A placement is wrong if the worker's hardware, as the head saw it in that
run's `table.txt`, cannot run the job. `analyze.py` has a Python copy of the
filter rule (`placement.Compatible` in the OpenTela branch). To check that
copy, every 503 reply from the router lists its reason for each node, and the
script stops if any of them differs from the copy. The script also stops if
the node id OpenTela names and the runner that answered do not match.

## Tests of the scripts

On a copy of the repo, each change below was made to one raw file. The
script stopped or the verdict turned to WRONG every time:

- a router reason changed -> STOP
- the node and runner of one reply disagree -> STOP
- one strict job moved to a worker that cannot run it -> H1 WRONG
- one score run in "stale" finished more than shortest-queue -> H2 WRONG
- one nvidia-smi call failed -> STOP
- no cost files -> H3 "not measured yet"

## Limits

- Time per request is measured by the sender, so it includes Python and
  local HTTP. Day 4 and Day 5 ran at different times on the same PC.
- Bytes added to a node record are computed from the reported values with
  Go's JSON field names. Week 6 measured the same numbers (103 and 129) on
  real propagated rows (`integration/propagation.md`).
- Network traffic of the CRDT was not measured.
