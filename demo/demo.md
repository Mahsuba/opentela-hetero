# Five-minute demo (Week 8 Day 6)

## What it shows
OpenTela sends a job to a worker that offers the right service. Its default router picks one at random and does not read the worker's hardware. In this demo, a job that needs a newer GPU goes to the wrong worker about half the time. With our change, each worker reports its CPU type and GPU details, the heads learn them through OpenTela's own shared table, and the head refuses workers that cannot run the job.

The demo follows five steps: baseline, capability discovery, propagation, decision, result. One script runs all of them and stops after each step, so nothing has to be typed or made up during the recording.

We did not invent hardware-aware scheduling. OpenTela's OSDI'26 paper already places models on GPUs by type and memory. Our change is a per-request check in the open-source router, with its cost measured.

## The setup
Everything runs on one PC (Ubuntu in WSL, AMD Ryzen 7 7700, RTX 5060).
- rtx-worker: my RTX 5060, read live. Compute capability 12.0, 8151 MiB.
- t4-worker: 2x Tesla T4 (7.5, 15360 MiB each), loaded from a real Kaggle capture. This node is emulated: the hardware was on Kaggle, the node runs on my PC.
- head-off: OpenTela as it is (OF_HETERO_PLACEMENT=off).
- head-strict: with our filter (OF_HETERO_PLACEMENT=strict).

Both heads use the same two workers at the same time. The mode switch is the only difference.

## Files
- demo/five-minute.sh: the demo, step by step. NOPAUSE=1 runs it without stopping.
- demo/five-minute-lib.sh: what each step does (send a job, read a node, print a table).
- It reuses demo/helpers.sh, demo/check.sh, experiment/run-jobs.sh and experiment/backend.py.
- Logs go to /tmp/d8 and are not saved in the repo, because they contain the node owner key and the PC name. The screen shows only short names (rtx-worker, t4-worker) and hardware.

## Before recording
In Ubuntu (WSL):
1. Build the node from branch hetero/capability-fields (../OpenTela = your OpenTela checkout):
   `(cd ../OpenTela/src && git status --short && CGO_ENABLED=0 go build -o /tmp/otela ./entry)`
2. Go to the repo root (the folder with demo/ and experiment/).
3. Practice without stops: `NOPAUSE=1 sh demo/five-minute.sh`. It should end with "with the hardware filter: 0 of 40".
4. Make the terminal big: maximize the window, font larger (Ctrl and +), at least 100 characters wide. Run `clear`.
5. Turn on Do Not Disturb in Windows. Close the browser and chat apps.

## Recording
Windows Game Bar records only the active window: Win+Alt+R starts and stops. The file goes to Videos\Captures. The recording has no voice: the screen text explains each step, starting with the question and ending with the cost and the limits. Run:

    sh demo/five-minute.sh

At each "[Enter]", wait until the text can be read, then press Enter. About 5 s after "Ready", 20 s after step 1, 15 s after step 2, 10 s after step 3, 20 s after step 4, 25 s after step 5. Stop the recording after "stopped".

## What to say (about 4.5 minutes, for a live version)
Start (30 s), while the nodes start:
"This is OpenTela, ETH's decentralized compute fabric. A job goes to any worker that offers the service. I want to know: if the workers share what hardware they have, can the router avoid sending jobs to machines that cannot run them, and what does that cost? Four nodes start on my PC: two workers and two heads."

Step 1, baseline (45 s):
"This job needs compute capability 8.0 or newer. Only the RTX worker has that. I send it 10 times to OpenTela as it is. Several go to the T4 worker, which cannot run it. The router picks at random. It does not read the hardware."

Step 2, capability discovery (40 s):
"Each worker now reads its own hardware when it starts: CPU type, GPU status, GPU name, compute capability, memory, and the time of the reading. The RTX is read live. The T4 is a real capture from Kaggle, replayed here, so that node is emulated."

Step 3, propagation (30 s):
"I did not write any new sending code. The hardware rides in the node record that OpenTela already shares between nodes. Here is what head-strict knows about the two workers."

Step 4, decision (45 s):
"Same job, sent to head-strict. It keeps the RTX and refuses the T4, and the log says why. A job nobody here can run, one that needs an arm64 CPU, is refused with a clear reason, instead of going to a wrong machine."

Step 5, result (60 s):
"Now all 50 jobs, 5 kinds, to both heads. OpenTela as it is sends many jobs with needs to a worker that cannot run them; the exact number changes each run because the pick is random. With the filter: zero, and no job that could run was refused. In Week 7 I repeated this on four cluster setups: zero wrong placements in every run. The cost was about 1.5 microseconds per job with 10 nodes, and about 103 extra bytes in the record of a node with one GPU."

End (20 s):
"Limits: one PC, the T4 and arm64 workers are saved profiles, a 200 reply means the job was delivered, not that it ran on a GPU, and the filter trusts what nodes report. The code, data and report are in the repository."

## What changes between runs
- Step 1 and head-off in step 5: the numbers change, because the pick is random. Around 5 of 10 and around 30 of 40 is normal.
- The "any" row changes for both heads, because both workers fit it.
- head-strict's other rows are the same every time: cc8 10 to rtx, free10g 10 to t4, cc8_free10g and arm64 10 refusals each.
- The "used" memory of the RTX changes a little each time.

## If something goes wrong
- "STOP: port ... busy": old nodes are still running. Close them (or restart WSL) and run again.
- "STOP: /tmp/otela not found": /tmp is wiped when WSL restarts. Build it again (step 1 above).
- "not ready after ... s": look at the logs in /tmp/d8.
- "CHECK: odd replies": a reply was not 200 or 503, or the two witnesses disagreed. Do not use that recording.
- Ctrl+C at any time stops every node.

## The recording
The video is not stored in git. It will be attached to the v1.0 release on GitHub.
- File: opentela-hetero-demo-captions.mp4 (1920x1032, no sound, the first 24 s of an unchanged screen cut off, one caption per step on the empty right side). The same video without captions: opentela-hetero-demo.mp4.
- Date: 2026-12-02, built from OpenTela branch hetero/capability-fields at 2618290
- Length: 1 min 57 s
- Step 1 wrong: 9 of 10
- Step 5 off / strict: 32 of 40 / 0 of 40; jobs refused although a worker could run them: 0

Captions (the numbers come from this recording):
1. What you are watching: 4 OpenTela nodes start on one PC: 2 workers that run jobs, 2 heads that hand out jobs.
2. Step 1: OpenTela as it is. This job needs a newer GPU. Only the RTX can run it. Yet 9 of 10 times it went to the T4. The router picks at random.
3. Step 2: each worker looks at itself. It reports its CPU type, its GPUs, their compute capability and memory. The T4 is a real Kaggle capture, replayed on this PC.
4. Step 3: the heads learn it. No new messages were added. The hardware travels inside the node record OpenTela already shares.
5. Step 4: the filter decides. Same job: it now goes only to the RTX, and the log says why the T4 was dropped. A job nobody can run is refused, with the reason, instead of going to a wrong machine.
6. Step 5: the result. 50 jobs to each head. OpenTela as it is: 32 of 40 jobs went to a worker that can't run them. With the filter: 0 of 40, and no good job was refused.
