<div align="center">

# OpenTela-Hetero

**Can a decentralized compute fabric place jobs better if it knows each machine's hardware,<br>and what does that knowledge cost?**

An 8-week research project on [OpenTela](https://github.com/eth-easl/OpenTela),
the open-source decentralized compute fabric from ETH Zurich's EASL lab.
<br><sub>An independent student project. It is not an official ETH Zurich or EASL project.</sub>

[Watch the demo](#watch-the-demo) ·
[Read the report (PDF)](report/OpenTela-Hetero_Report.pdf) ·
[See the results](#what-we-found) ·
[Run it yourself](#run-it-yourself) ·
[Code changes in OpenTela](https://github.com/Mahsuba/OpenTela/compare/4b6e90f...2618290)

<br>

<img src="report/figures/overview.svg" alt="One job that needs a newer GPU, three workers. OpenTela as it is picks one at random; with OpenTela-Hetero the router reads each worker's hardware note and sends the job only to the worker that fits." width="860">

</div>

<br>

## In short

OpenTela, ETH Zurich EASL's decentralized compute fabric, already shares each
node's GPU names and memory, but its open-source router picks a worker without
reading them. I asked: if the router uses richer hardware details, when does
placement improve, and what does it cost? I added four fields (CPU
architecture, GPU status, compute capability, reading time) to the record
OpenTela already shares, three request headers for job needs, and two modes
beside ETH's original. On one PC, with real OpenTela nodes and mostly real
hardware captures, the filter cut wrong placements from 48-62 of 80 to 0 in
every run, refusing no job that could run, at 1.5 microseconds per job (10
nodes). A free-memory picker finished 80 of 80 jobs with fresh reports, but
only 20 against shortest-queue's 40 with stale ones. Hardware identity is safe
to use; hardware load is only as good as its last update.

<br>

## Watch the demo

Two minutes, with captions, no sound. Four real OpenTela nodes on one PC:
two workers, one head running OpenTela as it is, one head with the hardware check.

https://github.com/user-attachments/assets/a908e079-47ba-49b4-b5d1-69844b786fa8

In this recording, OpenTela as it is sent 32 of 40 jobs with hardware needs to
a worker that cannot run them. With the hardware check: 0 of 40, and no job
that could run was refused. More in [demo/demo.md](demo/demo.md).

<br>

## The question

OpenTela joins many computers into one pool. A user sends a job, and OpenTela
picks one computer to run it. But computers differ: a new NVIDIA GPU, an older
one, no GPU, or a different kind of processor (amd64 or arm64). A job sent to
a computer that cannot run it fails.

The research question:

> When a decentralized compute fabric has richer hardware information, when
> does that improve placement correctness or useful performance, and what is
> the cost of discovering and sharing that information?

| | Question | Answered in |
|---|---|---|
| RQ1 | Does richer hardware information reduce wrong or wasteful placements? | H1, H2 |
| RQ2 | What does collecting and sharing it cost? | H3 |
| RQ3 | Does the benefit change when the information gets old? | H2 |
| RQ4 | Which hardware details actually matter? | H1 (refusal reasons) |

The three hypotheses and their pass rules were written down and committed
before any experiment ran: [experiments/hypotheses.md](experiments/hypotheses.md).

<br>

## What I changed

All changes are on branch
[`hetero/capability-fields`](https://github.com/Mahsuba/OpenTela/tree/hetero/capability-fields)
of my OpenTela fork: 11 code files (481 lines added, 6 removed) and 8 test
files (532 lines), on top of ETH's commit `4b6e90f`.

1. **Read the hardware.** Each node reads its CPU type, GPU status (ok, no GPU,
   tool missing, tool failed), and each GPU's compute capability, plus the
   time of the reading. It can also load a saved profile instead, so a real
   capture from another machine can be replayed.
2. **Share it.** Four new fields in the hardware note each node already
   shares. They travel through OpenTela's own CRDT table, with no new
   messages. A node record grows by 103 bytes for one GPU.
3. **Place the job.** A job states its needs in three request headers. One
   setting, `OF_HETERO_PLACEMENT`, chooses the mode:
    - `off`: OpenTela exactly as it is (the headers are not even read).
    - `strict`: skip workers that do not fit. Unknown counts as "does not fit".
      If nobody fits, the reply is a 503 with the reason for each worker.
    - `score`: strict, then pick the worker with the most free GPU memory.

<p align="center">
<img src="report/figures/architecture.svg" alt="Architecture: grey boxes are ETH's unchanged code, orange boxes are new or changed by OpenTela-Hetero." width="860">
</p>

The idea of hardware-aware scheduling is not new. OpenTela's OSDI'26 paper
already places models on GPUs by type and memory, and ETH's docs suggest
weighting by free GPU memory. This project builds the per-request check in
the open-source router and measures what it gains and what it costs.

<br>

## What we found

All three hypotheses held by the rules frozen before the runs.
Every number below comes from [analysis/summary.txt](analysis/summary.txt),
which a script makes from the saved raw runs.

**H1: the check removes wrong placements, and refuses nothing that could run.**
Four cluster setups, 5 runs each, 80 tries with hardware needs per run.

<p align="center">
<img src="figures/h1-wrong-placements.svg" alt="H1: OpenTela as it is sends 48 to 62 of 80 jobs to a worker that cannot run them; with the strict filter, 0 in every run." width="760">
</p>

Many of those wrong placements were jobs that no worker could run (added on
purpose). For those, the check gives a fast, clear "no" instead of a wrong
placement. The jobs that really moved to a worker that fits were 8 to 22 per
run in the mixed clusters, and 0 in the cluster of identical workers, as
expected.

**H2: picking by free GPU memory wins with fresh reports, and loses with old ones.**

<p align="center">
<img src="figures/h2-jobs-finished.svg" alt="H2: with true reports, score finishes 80 of 80 jobs versus 56 to 61 for random and 59 to 60 for shortest-queue; with stale reports, score finishes 20 versus 40." width="760">
</p>

With true reports, the score picker finished 80 of 80 jobs. With old reports,
it kept sending jobs to a GPU that had filled up after its last report, and
finished only 20, against 40 for shortest-queue. OpenTela re-sends a node's
record only when something happens, not on a timer, so the free-memory number
can be old. This loss was predicted before the run.

**H3: the cost is small.**

| What | Cost |
|---|---|
| Filter time per job | 0.4 µs (2 nodes), 1.5 µs (10), 16.3 µs (100), 181.8 µs (1000) |
| Whole request, strict minus off | between 0.01 ms less and 0.03 ms more |
| Node record size | +103 bytes (1 GPU), +129 bytes (2 GPUs), +85 bytes (no GPU) |
| Reading the hardware | one extra `nvidia-smi` call (about 58 ms), at start or after an event, never per job |

**RQ4: which details mattered.** In the clusters that mixed amd64 and arm64,
CPU type and GPU status moved jobs. In the cluster with two GPU generations,
compute capability and free memory moved jobs.

The full story, including what did not improve:
[week7-results.md](week7-results.md) and the
[report](report/OpenTela-Hetero_Report.pdf) (10 pages).

<br>

## Run it yourself

There are three levels. Each needs a little more than the one before.

**1. Remake every number and figure from the saved runs** (Python 3 only, a few seconds)

```sh
git clone https://github.com/Mahsuba/opentela-hetero.git
cd opentela-hetero
sh experiments/check-raw.sh results/raw
python3 analysis/analyze.py && python3 analysis/figures.py
git status --short analysis figures
```

The first command checks that no saved run was changed by hand (74 runs).
If the last command prints nothing, the committed numbers and figures are
exactly what the scripts make.

**2. Run the live demo** (Linux, Go 1.26 or newer, Python 3, curl, an NVIDIA GPU with `nvidia-smi`)

```sh
git clone -b hetero/capability-fields https://github.com/Mahsuba/OpenTela.git
git clone https://github.com/Mahsuba/opentela-hetero.git
(cd OpenTela/src && CGO_ENABLED=0 go build -o /tmp/otela ./entry)
cd opentela-hetero
NOPAUSE=1 sh demo/five-minute.sh
```

It starts four nodes, sends the same jobs to both heads, prints the result,
and stops every node. It takes one to two minutes. Leave out `NOPAUSE=1` to
stop after each step.

**3. Check everything** (same needs as level 2, plus the Python package `jsonschema`)

In fresh clones placed side by side as in level 2, from the `opentela-hetero` folder:

```sh
sh release-candidate/check-all.sh
```

11 checks, each printing PASS or FAIL: clean checkouts, no personal paths or
secrets, formatting, all Go and OpenTela tests, the profiler, the raw runs, the
analysis, and the live demo. See [release-candidate/README.md](release-candidate/README.md).

<br>

## Limits

- Everything ran on one PC. The T4 and arm64 workers are real hardware
  captures replayed on that PC (one arm64 profile is hand-written).
- GPU memory in the test workers was pretend. A 200 reply means the job was
  delivered to a worker with room, not that a model ran on a GPU.
- The check trusts what each node reports about itself.
- OpenTela's check for signed programs was turned off, as in ETH's own
  integration tests, because the nodes were built from source.
- Not measured: the real network traffic of the shared table, and how long a
  newly joined node sees others without their hardware.

<br>

## What comes next

The results point to five next experiments, in this order:

1. **Filter + shortest-queue.** Combine the hardware check with ETH's
   shortest-queue picker. Shortest-queue counts the jobs it has sent itself, so
   it is never out of date. The goal: keep 0 wrong placements without the loss
   seen with stale reports.
2. **Back off after "no room".** When a worker answers 507 (full), stop sending
   to it until it reports again.
3. **Count your own jobs.** Let the picker subtract the memory of the jobs it
   has just sent, instead of waiting for the next report.
4. **Fresher reports.** Re-send a node's record on a timer, or when its free
   memory changes a lot, and measure the extra network traffic this costs.
5. **Real machines.** Run on several real machines: an arm64 Mac, an AMD GPU,
   and a Slurm slot, where `nvidia-smi` may list more GPUs than the job may use.

<br>

## What is in this repository

Read from top to bottom to follow the project in order.

| Folder or file | What it holds |
|---|---|
| [report/](report/) | The [report](report/OpenTela-Hetero_Report.pdf) (PDF and Word), the [one-page story](report/story.md), the [design](report/design.md), and the [evaluation setup](report/evaluation.md) |
| [week4/](week4/) | Reading OpenTela's code: node state, discovery, scheduler, propagation, the research gap |
| [resourceprofiler-v1/](resourceprofiler-v1/) | The hardware profiler (Go, tested), its JSON schema, and real captures |
| [design/](design/), [integration/](integration/), [placement/](placement/) | Which fields and why, how they reach other nodes, the compatibility rules |
| [experiment/](experiment/), [demo/](demo/) | The first side-by-side runs and the demo scripts |
| [experiments/](experiments/) | Frozen hypotheses, workloads, clusters, and the scripts that ran Week 7 |
| [results/raw/](results/raw/) | Every saved run, with fingerprints (SHA256SUMS) |
| [analysis/](analysis/), [figures/](figures/) | Scripts that turn raw runs into numbers and figures |
| [week7-results.md](week7-results.md) | What improved, what did not, and why |
| [release-candidate/](release-candidate/) | One script that checks the whole project from fresh clones |
| [week5/](week5/), [learning/](learning/) | How the profiler was built step by step, and practice files from the first weeks |

The OpenTela code changes live in a separate repository:
[Mahsuba/OpenTela, branch hetero/capability-fields](https://github.com/Mahsuba/OpenTela/tree/hetero/capability-fields).

<br>

## Versions

| What | Version |
|---|---|
| This release | `v1.0` |
| OpenTela with the changes | [`2618290`](https://github.com/Mahsuba/OpenTela/commit/2618290) on branch `hetero/capability-fields` |
| ETH's OpenTela it starts from | [`4b6e90f`](https://github.com/eth-easl/OpenTela/commit/4b6e90f) |
| Machine | Ubuntu 26.04.1 on WSL2, AMD Ryzen 7 7700, NVIDIA RTX 5060, Go 1.26.8, Python 3.14.4 |

<br>

## How this work was done

I planned the eight weeks, chose the questions and hypotheses, ran every
command and experiment on my own PC, and checked every result. Much of the
code and text was drafted with Claude, an AI assistant. I reviewed it, ran
it, tested it, and kept only what I could run and explain. The commit history
shows the work day by day.

<br>

## Thanks

OpenTela is built by ETH Zurich's
[Efficient Architectures and Systems Lab](https://github.com/eth-easl).
This project only adds to it, and all credit for OpenTela itself goes to its authors.

<br>

---

<div align="center">

**Mahi Islam** · Computer Science, North South University, Bangladesh ·
[github.com/Mahsuba](https://github.com/Mahsuba)

Released under the [Apache License 2.0](LICENSE), the same license as OpenTela.

</div>
