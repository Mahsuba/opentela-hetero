# Evaluation: how we tested, and how to repeat it

This page is the recipe for our experiments: the machine, the test
setups, the jobs, what we measured, and the exact commands. The results
themselves are in [`week7-results.md`](../week7-results.md). At the end we
show that a fresh copy of the code really does repeat one headline result.

## 1. The machine

Everything ran on one PC, on Ubuntu inside Windows (WSL2).

| Part | What we used |
|---|---|
| CPU | AMD Ryzen 7 7700 (8 cores) |
| Memory | 7 GiB seen by WSL |
| GPU | NVIDIA GeForce RTX 5060, 8151 MiB, driver 616.92 |
| System | Ubuntu 26.04.1 LTS, kernel 6.18.58.1-microsoft-standard-WSL2 |
| Tools | Go 1.26.8, Python 3.14.4 (standard library only), git 2.53.0, curl |

Two other machines appear only as saved hardware reports, captured
earlier with our `resourceprofiler` tool: a Kaggle notebook (2x Tesla T4)
and a GitHub Linux arm64 machine. No job ran on them.

## 2. What one test run looks like

One run starts 5 programs on the PC and stops them at the end:

- **1 head** (OpenTela, node seed 1, web port 8092). It receives every job.
  Its mode is `off` (ETH's routing), `strict` or `score`.
- **2 workers** (OpenTela, node seeds 2 and 3). Each offers the service
  `echo` and reports its hardware: either read live from the RTX 5060, or
  a saved report (`OF_HETERO_PROFILE`).
- **2 stand-in runners** (`experiments/runner.py`). Small Python programs
  that answer the jobs. They pretend to use GPU memory and reply 507 when
  a job does not fit. They do no real GPU work.

Fixed seeds give the same node IDs in every run. Ports come from the seed
(`experiments/clusters.py`). All nodes run with
`OF_SECURITY_REQUIRE_SIGNED_BINARY=false`, as in ETH's own tests.

## 3. The five test clusters (`experiments/clusters.json`)

| Cluster | Worker A | Worker B | What it tests |
|---|---|---|---|
| `same` | t4a: Kaggle 2x T4 | t4b: Kaggle 2x T4 | identical workers |
| `mixed_arch` | rtx: my RTX 5060, live | arm: hand-written arm64, no GPU tool | different processors |
| `mixed_arch_real` | rtx: live | arm: real GitHub arm64 capture | same, with a real capture |
| `mixed_gpu` | rtx: live | t4: Kaggle 2x T4 | different GPUs |
| `stale` | rtx: live | t4: Kaggle 2x T4, but its runner acts as if 12000 MiB per GPU is already taken | an out-of-date report |

`clusters.py` checks the fingerprint of every saved report and stops if a
file changed, so every run uses the same hardware reports.

## 4. The jobs (`experiments/workloads.json`)

**H1 (does the job reach a worker that can run it?):** 9 jobs, each tried
10 times, one at a time: 90 requests per run.

| Job | Needs | Kind |
|---|---|---|
| `any` | none | control |
| `cpu_amd64`, `cpu_arm64` | processor type | CPU only |
| `gpu_any` | 1 MiB free GPU memory | needs a GPU |
| `cc8`, `free10g`, `cc8_free10g` | GPU generation 8.0, 10000 MiB free, or both | specific GPU |
| `cc13`, `arm64_gpu` | GPU generation 13.0; arm64 with a GPU | nobody can run them (on purpose) |

**H2 (does the job finish?):** 10 rounds of 8 jobs sent at the same time.
Each job holds 3000 MiB of pretend GPU memory for 2 seconds.

The job list has no randomness: `experiments/expand.py` always makes the
same lines. Their fingerprints are recorded in every run
(`0401e42def10c3c4` for H1, `20a18617...` for H2).

## 5. What we compared

| Day | Hypothesis | Settings | Runs |
|---|---|---|---|
| Day 4 (before) | H1 | `off` + ETH's random picker, 4 clusters | 5 each |
| Day 4 (before) | H2 | `strict` + ETH's random picker, and + ETH's shortest-queue picker, on `mixed_gpu` and `stale` | 5 each |
| Day 5 (after) | H1 | `strict` + random picker, same 4 clusters | 5 each |
| Day 5 (after) | H2 | `score`, on `mixed_gpu` and `stale` | 5 each |
| Day 5 | control | Day 4 settings on the new program, to show `off` and `strict` did not change | 2 |

The only randomness is ETH's random picker. That is why every setting ran
5 times. The rule, written down before any run
([`experiments/hypotheses.md`](../experiments/hypotheses.md)): a difference
counts only if every run of one side beats every run of the other.

## 6. What we measured

- **Wrong placement (H1):** a job delivered (reply 200) to a worker whose
  hardware, as the head saw it in that run (`table.txt`), cannot run it.
  Counted out of the 80 tries that have needs.
- **False refusal (H1):** a 503 although some worker could run the job.
- **Jobs finished (H2):** replies 200 out of 80. A 507 means the runner had
  no room. "Most possible" comes from the room each runner started with.
- **Cost (H3):** time of the filter (Go benchmark with 2, 10, 100 and 1000
  nodes), extra time per request (measured by the sender), time of the
  extra `nvidia-smi` call, and bytes our fields add to a node's note.
- **Two safety checks** in `analysis/analyze.py`: every 503 reason from the
  router must match a separate Python copy of the rule, and the node
  OpenTela names must match the runner that answered. If not, it stops.

## 7. All commands

From the root of the workspace, with `/tmp/otela` built from the OpenTela
branch (see `report/design.md`, section 8):

```
sh experiments/baseline.sh                 # Day 4: 40 runs, about 21 minutes
sh experiments/hetero.sh                   # Day 5: 32 runs, about 15 minutes
python3 experiments/nvsmi-time.py > results/raw/cost/nvidia-smi.tsv
sh experiments/check-raw.sh results/raw    # nothing changed by hand?
python3 analysis/analyze.py && python3 analysis/figures.py
```

The filter benchmark runs in OpenTela's `src/` folder:
`CGO_ENABLED=0 go test -run '^$' -bench HeteroFilter -benchmem -count 5 ./internal/server/`

Each run saves `requests.tsv` (one line per job), `table.txt` (the head's
view of the workers), the runners' logs, `run-info.txt` (commits and
fingerprints) and `SHA256SUMS`. Raw node tables and node logs are not
saved, because they contain the wallet key and the PC name.

## 8. Repeating one headline result from a fresh copy

On 2026-12-01 we started from empty folders, the way a stranger would,
and repeated H1 on `mixed_gpu` once with `off` and once with `strict`:

```
mkdir /tmp/repro && cd /tmp/repro
git clone -b hetero/capability-fields https://github.com/Mahsuba/OpenTela.git
git clone https://github.com/Mahsuba/opentela-hetero.git
(cd OpenTela/src && CGO_ENABLED=0 go build -o /tmp/otela ./entry)
cd opentela-hetero && export ETH=/tmp/repro/OpenTela
sh experiments/run-one.sh h1 mixed_gpu off random results/raw/baseline/h1/mixed_gpu/run6
sleep 3 && sh experiments/run-one.sh h1 mixed_gpu strict random results/raw/hetero/h1/mixed_gpu/run6
python3 analysis/analyze.py > /dev/null && grep run6 analysis/h1-runs.csv
```

Saving the new runs as "run6" lets the same `analyze.py` that made the
report's numbers score them. Each run took under a minute.

| Out of 80 tries with needs | Week 7 (5 runs) | Fresh copy (1 run) |
|---|---|---|
| `off`: wrong placements | 48 to 52 | 48 |
| `off`: wrong, although the other worker fitted | 8 to 12 | 8 |
| `strict`: wrong placements | 0 | 0 |
| `strict`: false refusals | 0 | 0 |
| `strict`: delivered / refused | 50 / 40 | 50 / 40 |

Both runs used the same job list as Week 7 (`requests sha256:
0401e42def10c3c4`), a program built from the fresh copy (OpenTela
`2618290`, sha256 `3eaab426c679fb85`) and workspace `b74c978`. The filter
logged 80 times in `strict` and 0 times in `off`. `analyze.py` checked all
80 router reasons of the `strict` run against its copy of the rule: all
equal. Both runs are saved in `results/raw/repro/`, and
`sh experiments/check-raw.sh results/raw/repro` says OK.

## 9. Things that change between repeats

- `off` uses ETH's random picker, so its numbers move a little each run
  (48 to 52 here). `strict` gives the same answer every time for jobs with
  needs.
- The program's fingerprint changes with every build, because Go stamps
  the folder path and the commit into it (75,809,251 bytes today against
  75,809,435 on Day 5). The code was the same except for one comment.
- The RTX worker reads its used memory live, so that number differs run
  to run (for example 704 to 1101 MiB). No H1 job sits close enough to
  that limit for this to change a result.
- Times depend on the PC. The time per request was measured by the Python
  sender, so it includes Python and local web traffic.
- The `rtx` worker needs an NVIDIA GPU with `nvidia-smi`. The `same`
  cluster uses only saved reports, so it should run on a PC without a GPU,
  but we have not tried that.
