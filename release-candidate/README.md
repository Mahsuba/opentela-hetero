# Release candidate: every check, from a clean checkout

This folder holds one script, `check-all.sh`, that checks the whole
project the way a stranger would meet it: two fresh clones from GitHub,
then 11 checks, each printing PASS or FAIL.

## How to run it

```
mkdir /tmp/rc && cd /tmp/rc
git clone -b hetero/capability-fields https://github.com/Mahsuba/OpenTela.git
git clone https://github.com/Mahsuba/opentela-hetero.git
cd opentela-hetero
sh release-candidate/check-all.sh
```

It needs Go 1.26 or newer, Python 3 with `jsonschema`, `curl`, and an
NVIDIA GPU with `nvidia-smi`. It finds OpenTela at `../OpenTela` (or set
`ETH=/path/to/OpenTela`). It takes 2 to 4 minutes. The details of each
check go to `/tmp/rc-check/`.

## The 11 checks

| # | Check | Passes when |
|---|---|---|
| 1 | Clean checkouts | no changed files in either repo, OpenTela on `hetero/capability-fields` |
| 2 | No personal paths | no `/mnt/c`, `/home/` or `Users/user` in any script or code, in both repos |
| 3 | No secrets | no private keys, no node-table rows (they hold the owner key), no real GPU IDs (only the 2 fake ones in tests) |
| 4 | Formatting | every workspace Go file is `gofmt`-clean; our OpenTela files too (OpenTela files that ETH left unformatted stay as they were) |
| 5 | Workspace Go | `go vet` and `go test` for every Go program in the workspace |
| 6 | Python and shell | every `.py` file compiles, every `.sh` file parses |
| 7 | OpenTela | `go vet` on our 3 packages, **all** OpenTela tests, build `/tmp/otela` |
| 8 | Profiler | a live reading of this PC and the 3 examples pass the schema |
| 9 | Raw results | `experiments/check-raw.sh`: no saved run was changed by hand |
| 10 | Analysis | `analyze.py` and `figures.py` remake exactly the committed numbers and figures |
| 11 | Demo | 4 nodes run live; strict head: 0 of 40 wrong, 0 fitting jobs refused, 0 other replies, 0 mismatches; off head: more than 0 wrong |

To show the checks can fail, problems were planted one at a time in a
copy (a personal path, a real-looking GPU ID, a node-table row, a badly
formatted Go file in each repo, an extra file). Each turned its check to
FAIL.

## Result (2026-12-01)

On my PC (Ubuntu 26.04.1 on WSL2, Go 1.26.8, Python 3.14.4, RTX 5060),
from fresh clones of workspace `b5dc414` and OpenTela `2618290`:
**11 of 11 checks passed.**

- OpenTela tests: 18 packages ok, 0 FAIL. Program built: 75,809,243 bytes,
  sha256 `493bbbc317069adc...`.
- Profiler: the live reading and all 3 examples PASS the schema.
- Raw results: OK, 74 runs (40 Day 4, 32 Day 5, 2 reproduction).
- Demo: off head 32 of 40 wrong (chance is about 30), strict head 0 of 40.

A first try printed `OpenTela ... (/tmp/repro/OpenTela)`: a setting from
the Day 3 reproduction (`export ETH=...`) was still active in the terminal,
so OpenTela was checked from that older clone (same commit, clean). It was
run again with the setting removed and a new workspace clone. The result
above is from that second run.

## What was cleaned on Day 4

- The practice files from Weeks 1 to 3 moved from the root to `learning/`
  (with a README), and their Go files were formatted with `gofmt`. Nothing
  else used them.
- `experiments/run-one.sh` and `demo/run-demo.sh` had my PC's OpenTela path
  built in. It is now `../OpenTela`. That path is only written into
  `run-info.txt`. The Week 7 runs were made with the older version, which
  is still in the git history.
- The `run-one.sh` comment now lists all three modes (it said only
  `off|strict`).
- Three Week 6 notes said something was "not yet" done that was done later.
  Each got a dated "Update (Week 8)" at the end instead of being rewritten.
- `__pycache__/` is ignored, so running the checks leaves no stray files.

## Left as it is, on purpose

- Day notes in `week4/`, `week5/` and the Week 6 folders mention my PC's
  name and the path where I ran commands. They record what happened. They
  are not secrets, and no script depends on them.
- 21 OpenTela files that ETH left unformatted (including `structs.go`,
  where we added fields) were not reformatted, so our change stays small.
