# Day 5 predictions (written before any Day 5 run)

Committed together with experiments/hetero.sh, before the batch. Worked
out from the jobs, the clusters and the saved profiles, using the same
check as the filter (placement.Compatible). The rtx is read when its node
starts; these numbers assume 6000 to 8151 MiB free, as on Day 4 (7204),
which gives its runner room for 2 jobs of 3000 MiB.

- Control, new binary, Day 4 settings: h1 mixed_gpu off: all 90 jobs get
  200, 0 filter log lines. h2 stale strict shortest-queue: 40 of 80 jobs
  finish (Day 4: 40 in every run).
- H1 strict, every run: 0 jobs sent to a node whose reported hardware does
  not fit, and every 503 is a job that no worker can run. Jobs delivered
  out of 90: same 40, mixed_arch 50, mixed_arch_real 50, mixed_gpu 50.
- H2 score, every run: all 80 jobs go to t4, none to rtx. mixed_gpu: 80 of
  80 finish. stale: 20 of 80 finish (2 per round), the other 60 get 507.
