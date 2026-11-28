# Saved profiles for arm64 nodes

My PC is amd64. In the experiments, an arm64 node is a node on my PC that
reports a saved profile (`OF_HETERO_PROFILE`). The node itself still runs on
my PC.

- `arm64-handwritten.json`: written by hand on 2026-11-28, before any real
  arm64 capture existed. Used by cluster `mixed_arch`.
- `github-linux-arm64.json`: real capture. Our profiler (resourceprofiler-v1)
  ran on GitHub's free Linux arm64 machine (`ubuntu-24.04-arm`, CPU
  Neoverse-N2). Used by cluster `mixed_arch_real`.
- `github-macos-m1.json`: real capture on GitHub's Mac (`macos-15`, "Apple M1
  (Virtual)"). Kept as evidence. Same content as the Linux one except the time.

## How they were made

Workflow `.github/workflows/arm64-capture.yml` (commit 82b1e6f), started by
hand on 2026-11-28: run 46157194226,
https://github.com/Mahsuba/opentela-hetero/actions/runs/46157194226
GitHub deletes run logs and files after about 90 days, so the results are
written down here. Anyone can start the workflow again (Actions tab); only
`collected_at` will differ.

## What the run showed

| | Linux arm64 | Mac M1 |
|---|---|---|
| `uname -sm` | Linux aarch64 | Darwin arm64 |
| profile | arm64, tool_missing, no GPUs | arm64, tool_missing, no GPUs |
| schema check | PASS | PASS |
| `go test ./...` | passed | passed |
| program built for amd64 | did not start: Exec format error, exit 126 | ran |

On Linux arm64 a program built for amd64 does not start at all. The Mac ran
it, most likely through Apple's Rosetta 2 translator (not checked). So arm64
does not always mean "cannot run amd64". Our strict filter refuses every
arm64 node for an amd64 job. That is safe for Linux arm64, but it turns away
a Mac that could run the job more slowly.

These are GitHub's virtual machines, not machines I own. They have no NVIDIA
or AMD GPU tool, so the profiler says tool_missing (cannot tell), not "no GPU".

## Check on a friend's MacBook (2026-11-28)

Over AnyDesk, typed by hand, nothing installed or copied: `uname -m` said
arm64, the chip is an Apple M5, and `arch -x86_64 /usr/bin/true` worked
(Rosetta is installed). This supports the Rosetta explanation above. File
copy was blocked, so the profiler did not run on this Mac.
