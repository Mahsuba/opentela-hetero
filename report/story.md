# OpenTela-Hetero: the whole project on one page

## 1. Problem

OpenTela, made by ETH Zurich's EASL lab, joins many computers into one shared
pool. A user sends a job, for example a question for an AI model, and OpenTela
picks one computer to run it. But the computers differ. Some have a new NVIDIA
GPU (the chip that runs AI models), some an older one, some none, and some use
another kind of processor (amd64 or arm64; a program built for one usually
does not run on the other). A job sent to a computer that cannot run it fails.

## 2. Observation

I read OpenTela's code (version 4b6e90f). Every computer already shares a short
note about its hardware: GPU names and GPU memory. But the part that picks a
computer for a job never reads that note. It finds the computers that offer the
requested AI model, then picks one at random (or the shortest queue, if set).

## 3. Gap

This is a choice, not a mistake: ETH's documents say checking hardware belongs
to another layer, and suggest "pick by free GPU memory" as a possible next
step. The note also leaves out the processor type, the GPU generation (called
compute capability), and whether "no GPU" means none or "the GPU tool did not
answer". Open question: if the picker uses these details, how much does it
help, and what does it cost?

## 4. Hypotheses (written down before any test)

- H1: A hardware check stops jobs going to computers that cannot run them,
  without turning away jobs that could run.
- H2: Picking the most free GPU memory finishes more jobs than ETH's pickers,
  but only while the memory numbers are up to date.
- H3: The extra cost is small (under 1 ms per job).

## 5. Design

- A small tool reads a computer's processor type, GPUs, GPU generation, memory,
  and a status: ok, no GPU, tool missing, or tool failed.
- Four new fields in OpenTela's hardware note. They reach other computers
  through OpenTela's own sharing system, with no new sharing code.
- A job states its needs in three request headers.
- One setting picks the mode: off (ETH's original), strict (skip computers that
  do not fit; unknown counts as "does not fit"), score (strict, then most free
  GPU memory).

## 6. Evaluation

All on my PC, two workers per test: my real RTX 5060, or a saved hardware
report (real captures from Kaggle 2x T4 and a GitHub arm64 machine, one
hand-written arm64). Same jobs for every mode, 5 runs each, pass rules fixed
before the runs.

- H1 holds. Jobs sent to a computer whose own note says it cannot run them,
  out of 80: off 48 to 62, strict 0 in every run, 0 jobs wrongly turned away.
- H2 holds, both ways. With up-to-date numbers, score finished 80 of 80 jobs
  (random 56 to 61, shortest queue 59 to 60). With old numbers, score finished
  only 20 (shortest queue 40): it kept choosing a GPU that was full but still
  looked free, because OpenTela re-sends a note only when something happens,
  not on a timer.
- H3 holds. The check takes 0.18 ms even with 1000 computers; the note grows by
  103 bytes for a computer with one GPU.

## 7. Limitations

One PC. GPU memory in the test workers was pretend, so "finished" means
delivered to a worker with room, not that a model really ran. The check trusts
each computer's own note. Many wrong jobs could run nowhere (added on purpose),
so for them the check only gives a fast "no". Network traffic was not measured.

**Lesson:** more hardware detail helps only while it is fresh. Next step:
combine the check with ETH's shortest-queue picker. Full numbers:
`week7-results.md`.
