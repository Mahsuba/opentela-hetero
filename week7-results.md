# Week 7 results: what improved, what did not, and why

All numbers come from `analysis/summary.txt` and `analysis/*.csv`, which
`analysis/analyze.py` makes from the saved raw runs in `results/raw/`.
Nothing here is typed from memory. Figures: `figures/*.svg`.
Rules for "holds" / "wrong" were frozen on Day 1 in `experiments/hypotheses.md`.

## One honest conclusion

Richer hardware info helps when the reports are fresh: the filter removed all
wrong placements (about 55 of 80 -> 0), and the score picker finished 80 of 80
jobs vs about 60 for ETH's pickers. But it hurts when the reports are stale:
the picker trusts old free-memory numbers, sends jobs to a GPU that is already
full, and finishes only 20 vs 40.

## One limitation

Everything ran on one PC with two workers per test and pretend GPUs, so we
cannot claim the same results on a real cluster with many machines over a
real network.

## What improved

| What | ETH (off / random / shortest-queue) | Ours | Where |
|---|---|---|---|
| Wrong placements of 80 (H1) | same 50, mixed_arch 54-62, mixed_arch_real 55-62, mixed_gpu 48-52 | 0 in every run | summary.txt, figures/h1-wrong-placements.svg |
| False refusals (H1) | - | 0 in every run | summary.txt |
| Jobs finished of 80, reports true (H2) | random 56-61, shortest-queue 59-60 | score 80 (= most possible) | summary.txt, figures/h2-jobs-finished.svg |

- Wrong placement = a job was sent to a worker that, by its own report,
  cannot run it. False refusal = a job was refused although a worker could
  run it. 0 false refusals shows the filter did not "win" by refusing
  everything.
- The router's own reasons for every refusal (1700 node-reasons) were
  compared with a separate Python answer key: all equal.
- Which details moved a job to another worker (RQ4): in mixed_arch and
  mixed_arch_real, cpu_arch and gpu_status; in mixed_gpu, compute_capability
  and free_memory. In the same cluster, no detail moved any job.

Careful wording: ETH's router is not designed to check hardware (that is
another layer's job, `scheduling.mdx:18`). So the claim is "adding a hardware
filter removes wrong placements in our test clusters", not "OpenTela is
broken".

## What did not improve (regressions)

1. **Score picker with stale reports: 20 vs 40 (H2).** Our picker reads the
   reported free memory. The T4 filled up, but its report was not updated, so
   the picker kept sending jobs to the full T4. Those jobs were turned away
   (507) while the other GPU had room and got nobody. This is called herding.
   We predicted this on Day 1, so H2 holds, but it is still a real loss.
2. **Most "wrong" jobs became a refusal, not a success.** Of the wrong
   placements per ETH run, only some had another worker that fitted (column
   `wrong_but_other_fit` in `analysis/h1-runs.csv`): mixed_arch 14-22,
   mixed_arch_real 15-22, mixed_gpu 8-12, same 0. Only these were moved to a
   good worker. The rest, always 40 per run (50 in same), were jobs that no
   worker could run, which we put in the workload on purpose (Day 2,
   unsupported jobs). For them the filter only gives a fast "no" (503,
   0.40 ms) instead of a slow failure. So the size of the H1 headline
   (~55 -> 0) depends on how many impossible jobs the workload has.
3. **Same cluster: no placement changed.** When both workers are identical,
   the filter only refuses jobs nobody can run. It never moves a job.
4. **Reading hardware takes about twice as long.** ETH's nvidia-smi call is
   58.5 ms; ours is an extra call of 57.7 ms, so about 116 ms in total. Small,
   because it only happens when a worker starts or something changes, never
   on every job.
5. **Too strict for Macs with Rosetta (not measured).** The filter reads only
   cpu_arch. A Mac reports arm64, so an amd64 job is refused, although
   Rosetta could run it. That is a false refusal our tests could not see: no
   test worker had Rosetta, and the answer key uses the same rule.

## What it cost (H3, holds)

- Filter time: 0.4 / 1.5 / 16.3 / 181.8 us at 2 / 10 / 100 / 1000 nodes
  (limit 1 ms; 181.8 us = 0.18 ms).
- Extra time per delivered request, strict minus off: -0.01 to +0.03 ms
  (limit 1 ms).
- Bytes added to a node record: 103 (1 GPU), 129 (2 GPUs), 85 (arm64, no GPU
  tool).

## Why the stale case fails (root cause)

OpenTela re-sends a worker's record only when an event happens. There is no
timer (found in Week 4), so a report can stay old for a long time. ETH's
shortest-queue picker does not read reported memory; it counts the jobs it
sent itself, so that number is never old and it reached 40 (= most possible).

## What this experiment cannot prove

- That it works the same on a real cluster with many machines over a real
  network (one PC, two workers; T4 and arm64 workers are saved profiles; GPU
  memory in the runners is pretend).
- That "finished" jobs really ran: 200 means delivered to a worker with room,
  not that a model ran on a GPU.
- That workers tell the truth: the filter trusts each worker's own report.
- The network cost of spreading the records (CRDT traffic was not measured;
  bytes above are record size only).
- How long a new worker is listed without hardware info (newcomer window not
  measured).
- Inside a Slurm slot: nvidia-smi ignored CUDA_VISIBLE_DEVICES in our Kaggle
  test, so a worker may report more GPUs than it is allowed to use.
- Time per request was measured by the Python sender (includes Python and
  local HTTP), and Day 4 and Day 5 ran at different times. The Day 5 program
  has the score code added; off/strict behaviour was checked unchanged by
  tests and 2 control runs. The signed-binary check was off, as in ETH's
  tests.

## Future work

1. Filter + ETH's shortest-queue together: keep the filter's correctness,
   avoid herding on stale memory.
2. Picker keeps its own notes: subtract the memory of jobs it just sent
   (no network cost).
3. Re-announce on a timer, or when memory changes a lot, and measure the
   extra traffic (H3 / RQ3).

## Reproduce

```
python3 analysis/analyze.py && python3 analysis/figures.py
git status --short analysis figures   # prints nothing = same files
```
Raw results: baseline a89b4d0, intervention 548337c, cost 883c7b6;
analysis 8fcca19. OpenTela branch: Mahsuba/OpenTela hetero/capability-fields
c0a03c0.
