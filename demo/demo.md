# Five-minute demo

**Watch:** `opentela-hetero-demo-captions.mp4` (2 minutes, captions, no sound) on the [v1.0 release page](https://github.com/Mahsuba/opentela-hetero/releases/tag/v1.0).

## What it shows
OpenTela sends a job to a worker that offers the right service. Its default router picks one at random and does not read the worker's hardware. With our change, each worker reports its CPU type and GPU details, the heads learn them through OpenTela's own shared table, and the head refuses workers that cannot run the job.

The demo has five steps: baseline, capability discovery, propagation, decision, result.

We did not invent hardware-aware scheduling. OpenTela's OSDI'26 paper already places models on GPUs by type and memory. Our change is a per-request check in the open-source router, with its cost measured.

## The setup
Everything runs on one PC (Ubuntu in WSL, AMD Ryzen 7 7700, RTX 5060).
- rtx-worker: my RTX 5060, read live. Compute capability 12.0, 8151 MiB.
- t4-worker: 2x Tesla T4 (7.5, 15360 MiB each), loaded from a real Kaggle capture. This node is emulated: the hardware was on Kaggle, the node runs on my PC.
- head-off: OpenTela as it is (OF_HETERO_PLACEMENT=off).
- head-strict: with our filter (OF_HETERO_PLACEMENT=strict).

Both heads use the same two workers at the same time. The mode switch is the only difference.

## The recorded run (2026-12-02)
- Step 1: a job that needs compute capability 8.0 or newer, sent 10 times to OpenTela as it is, went to the T4 (7.5) 9 of 10 times.
- Step 5: 50 jobs to each head, 40 of them with hardware needs. OpenTela as it is sent 32 of 40 to a worker that cannot run them. With the filter: 0 of 40, and no job was refused that a worker could run.
- Built from OpenTela branch hetero/capability-fields at 2618290.

## Run it yourself
In Ubuntu, build the node from branch hetero/capability-fields (../OpenTela = your OpenTela checkout), then run the demo from this repo's root:

    (cd ../OpenTela/src && CGO_ENABLED=0 go build -o /tmp/otela ./entry)
    sh demo/five-minute.sh

Press Enter after each step. `NOPAUSE=1 sh demo/five-minute.sh` runs it without stopping. It takes one to two minutes and stops every node at the end (Ctrl+C also stops them).

- demo/five-minute.sh: the five steps. demo/five-minute-lib.sh: what each step does.
- It reuses demo/helpers.sh, demo/check.sh, experiment/run-jobs.sh and experiment/backend.py.
- Logs go to /tmp/d8 and are not saved in the repo, because they contain the node owner key and the PC name.

## What changes between runs
- Step 1 and head-off in step 5 change every run, because the pick is random. Around 5 of 10 and around 30 of 40 is normal.
- head-strict gives the same rows every run, except "any", which both workers fit.

## Limits
One PC. The t4-worker is emulated from a real capture. A 200 reply means the job was delivered, not that it ran on a GPU. The filter trusts what the nodes report.
