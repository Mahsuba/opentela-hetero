# Intervention raw results (Week 7 Day 5)

These are the "after" measurements: our change switched on, with the
same jobs (experiments/workloads.json), the same clusters
(experiments/clusters.json), the same run script (experiments/run-one.sh,
unchanged since Day 4) and the same order as the Day 4 baseline in
results/raw/baseline/. Only the mode is different.

## What ran

- H1: mode strict (our hardware filter, then ETH's random picker) on the
  clusters same, mixed_arch, mixed_arch_real and mixed_gpu. 90 jobs per
  run, one at a time.
- H2: mode score (our filter, then keep the worker with the most reported
  free GPU memory; a tie goes to ETH's random picker) on mixed_gpu and
  stale. 10 rounds of 8 jobs sent at the same time, each holding 3000 MiB
  of pretend GPU memory for 2 s, like Day 4.
- 5 runs of each setting, run k of every setting before run k+1 of any.

- Control, 2 runs first: Day 4 settings (h1 mixed_gpu off, h2 stale
  strict with shortest-queue) on the new binary, to show that adding
  score mode did not change off or strict.
- 32 runs in total, made with `sh experiments/hetero.sh` on 2026-11-29
  (about 15 minutes). Scripts and the predictions
  (experiments/day5-predictions.md) at commit 4bf79d8, committed before
  the batch. OpenTela branch at 64b8398, binary sha256 fa6da7046160add3.
  Every run-info.txt records these.

## Folder layout

h1/CLUSTER/runN/, h2/score/CLUSTER/runN/ and control/h1/off/mixed_gpu/run1,
control/h2/shortest-queue/stale/run1. Each run folder has the same files
as on Day 4 (see results/raw/baseline/README.md): requests.tsv, table.txt,
workers.tsv, runner-NAME.log, run-info.txt, SHA256SUMS.

## How to check

`sh experiments/check-raw.sh results/raw/hetero` checks that every
fingerprint still matches, no file was added or removed, every job has its
line, no run is unfinished, and no private node data is saved. Result on
2026-11-29: OK, 32 runs. Every run used the same two job lists as Day 4
(requests sha256 0401e42def10c3c4 for h1, 20a1861763a34fb6 for h2).

## Things to know

- The binary is not the one from Day 4, because it contains score mode.
  The off and strict code did not change (tests, and the 2 control runs).
- In score mode the head still writes its "hetero strict" log line, then
  one "hetero score" line. run-info.txt counts only the first kind, as on
  Day 4, so run-one.sh did not need to change.
- All nodes ran on one PC. Saved profiles and pretend GPU memory are
  labelled, as on Day 4. No job used a real GPU. A 200 reply means the job
  was delivered, not that it ran.
- Raw node tables and node logs are not saved (wallet key, PC name).
- Day 6 compares these files with results/raw/baseline/.
