# Baseline raw results (Week 7 Day 4)

These are the "before" measurements: ETH's own routing and ETH's own
pickers, on the fixed jobs (experiments/workloads.json) and the fixed
clusters (experiments/clusters.json). Day 5 runs our change on the same
jobs and clusters and saves to results/raw/hetero/.

## What ran

- H1: mode off (ETH routing, random picker) on the clusters same,
  mixed_arch, mixed_arch_real and mixed_gpu. 90 jobs per run, one at a time.
- H2: mode strict with ETH's random picker and with ETH's shortest-queue
  picker, on the clusters mixed_gpu and stale. 10 rounds of 8 jobs sent at
  the same time. Each job holds 3000 MiB of pretend GPU memory for 2 s. A
  runner with no room answers 507, and ETH does not retry a 507.
- 5 runs of each setting, 40 runs in total. Run k of every setting was done
  before run k+1 of any.
- Made with `sh experiments/baseline.sh` on 2026-11-29 (about 21 minutes).
  Scripts at commit 19cd632, OpenTela branch at e64bd1e, binary sha256
  73841da9433a981a. Every run-info.txt records these.

## Folder layout

h1/CLUSTER/runN/ and h2/PICKER/CLUSTER/runN/. Each run folder has:

- requests.tsv: one line per job: reply status, node (first 12 characters),
  runner name, job number sent back, GPU used, time in ms, raw reply.
- table.txt: the head's view of the 2 workers' hardware before the jobs.
- workers.tsv: the workers of this cluster (from experiments/clusters.py).
- runner-NAME.log: the stand-in runner's own log (free memory at start,
  then one line per job).
- run-info.txt: what ran, start and end time, commits, fingerprints of the
  binary and the job list, counts from the head's log.
- SHA256SUMS: fingerprints of all the files above.

## How to check

`sh experiments/check-raw.sh results/raw/baseline` checks that every
fingerprint still matches, no file was added or removed, every job has its
line, no run is unfinished, and no private node data is saved. Result on
2026-11-29: OK, 40 runs.

## Things to know

- All nodes ran on one PC. The T4 and arm64 workers report saved profiles
  (real captures, except the hand-written arm64 one). The runners only
  pretend; no job used a real GPU.
- A 200 reply means the job was delivered to a runner. It does not mean the
  hardware could run it. Day 6 counts wrong placements using table.txt.
- Before this batch, one run started by accident (code pasted into the
  terminal instead of nano) and was stopped with Ctrl+C. The scripts were
  not committed yet. That folder was deleted and all 40 runs were made from
  the start.
- Two test runs (h1 mixed_gpu, h2 stale with shortest-queue) were made in
  /tmp before the commit. They are not part of these results.
- Raw node tables and node logs are not saved, because they hold the wallet
  key and the PC name.
- The fingerprints show that files did not change after they were saved.
  They cannot show who made a file. The record for that is the commit,
  made right after the batch, together with the run-info.txt lines.
