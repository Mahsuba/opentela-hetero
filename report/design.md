# Technical design: exactly what OpenTela-Hetero changes

All code is on branch `hetero/capability-fields` of
[Mahsuba/OpenTela](https://github.com/Mahsuba/OpenTela/tree/hetero/capability-fields),
starting from ETH's commit `4b6e90f`. It adds 1013 lines and removes 6.
Only 4 of ETH's files are touched; everything else is 15 new files
(7 code, 8 tests). All file names below are in `src/internal/`.

Words used here:

- **Node**: one running copy of OpenTela. **Worker**: a node that offers an
  AI model. **Head**: the node that receives a job and passes it on.
- **Hardware note**: the record each node shares about its own hardware
  (`HardwareSpec` in the code).
- **Node table**: every node's copy of all nodes' notes.
- **Header**: a short `Name: value` line sent along with a web request.

## 1. The big picture

![Architecture](figures/architecture.svg)

The change has three parts, one per column. (1) A node reads more about its
own hardware. (2) That goes into its hardware note, which ETH's existing
sharing system copies to every node. (3) When a job arrives, a new filter
reads the notes and drops nodes that cannot run the job, before ETH's own
picker chooses.

## 2. Step by step, with real values

![Data flow](figures/data-flow.svg)

## 3. The hardware note: 4 new fields

| Field | Example | Meaning | How it is filled (live) |
|---|---|---|---|
| `cpu_arch` | `amd64` | kind of processor | Go's `runtime.GOARCH` |
| `gpu_status` | `ok` | `ok`, `none_found` (no GPU), `tool_missing`, `query_failed` | GPUs found: `ok`; neither `nvidia-smi` nor `rocm-smi` installed: `tool_missing`; else `query_failed` |
| `compute_capability` (per GPU) | `12.0` | GPU generation | a second `nvidia-smi` call (`name,compute_cap`); filled only if the GPU names line up one to one |
| `collected_at` | `2026-11-23T14:38:29Z` | when it was read (UTC) | the clock at reading time |

- An empty field means **unknown**, and it is not sent at all. Old and new
  nodes still work together: an old node ignores the new fields, and a new
  node treats missing ones as unknown.
- Instead of reading live, a node can report a saved file from our
  `resourceprofiler` tool: start it with `OF_HETERO_PROFILE=<file.json>`.
  A broken file is refused and the node reports `query_failed`.
- The note is filled when the node starts and whenever it re-announces
  itself. Re-announcing happens only after an event (for example a new
  connection), not on a timer.

## 4. How a job states its needs

| Header | Example | Rule |
|---|---|---|
| `X-Otela-Need-Arch` | `amd64` | processor type |
| `X-Otela-Need-Min-CC` | `8.0` | lowest GPU generation; must look like `8.0` |
| `X-Otela-Need-Min-Free-MiB` | `10000` | free GPU memory needed on one GPU; whole number, `0` = no need |

No header means no need. A badly written header gets reply 400 with the
reason.

## 5. The rule: "can this node run this job?"

`Compatible(job, node)` in `placement/compatibility.go` answers yes, or no
with a reason. It checks in this order:

1. **Processor.** If the job names one: node unknown gives
   `cpu_arch unknown`; a different one gives `cpu_arch amd64, job wants arm64`.
2. **No GPU needed?** Then the answer is yes.
3. **GPU status.** `none_found` gives `no GPU`. Anything other than `ok`
   gives `gpu_status unknown`.
4. **One GPU must meet every GPU need at the same time**, because a job runs
   on one GPU:
   - generation compared as numbers (12.0 is above 8.0; compared as text,
     "12.0" would come before "8.0"); an unknown generation fails;
   - free memory = total - used, must be at least the need; a negative
     "used" is not trusted.

   If no GPU passes: `no GPU meets min_cc and min_free_mib`.

The key idea: **unknown counts as "no"**. A wrong "no" is visible (the user
gets a reply with the reason); a wrong "yes" silently sends a job to a
machine that cannot run it.

## 6. Three modes, one switch

The setting `OF_HETERO_PLACEMENT` picks the mode. The filter
(`heteroFilter` in `server/hetero_router.go`) runs once per job, right
after ETH finds the nodes that offer the model and before ETH's permission
checks and picker.

| Mode | What happens |
|---|---|
| `off` (or empty) | Nothing. The headers are not even read, so routing is exactly ETH's. This is the baseline. |
| `strict` | Keep only the nodes where `Compatible` says yes, in the same order. If none is left, reply 503 with every node's reason, e.g. `{"error":"no provider meets the hardware needs","refused":{...}}`. |
| `score` | Do `strict` first. Then, if the job needs a GPU, keep only the node(s) whose best fitting GPU has the most free memory (`BestFreeMiB` in `placement/score.go`, `keepMostFree` in `server/hetero_score.go`). Ties are all kept and ETH's picker chooses among them. |
| anything else | Reply 500, so a typo can never quietly run the wrong mode. |

## 7. Exact changes to ETH's files

| File | Change |
|---|---|
| `common/structs.go` | 4 new fields (3 old lines only re-spaced) |
| `protocol/node_table.go:725` | `myself.Hardware.GPUs = platform.GetGPUInfo()` became `myself.Hardware = platform.GetHardwareSpec()` |
| `protocol/registrar.go:253, :266` | the same swap when a node re-announces |
| `server/proxy_handler.go` | 6 lines added after line 769: call `heteroFilter`, stop if it already replied |

New code files: `platform/capability.go` (live reading), `platform/profile_file.go`
(saved profile), `placement/compatibility.go` (the rule),
`placement/score.go` (free memory), `server/hetero_placement.go` (headers,
modes, filter), `server/hetero_router.go` (connects it to the request path),
`server/hetero_score.go` (score mode). Each has a `_test.go` file next to
it, plus `server/hetero_bench_test.go` for the speed test.

## 8. Build it and check it yourself

In a Linux terminal with Go 1.26 or newer:

```
git clone -b hetero/capability-fields https://github.com/Mahsuba/OpenTela.git
cd OpenTela/src
CGO_ENABLED=0 go test ./internal/placement/ ./internal/platform/ ./internal/server/
CGO_ENABLED=0 go build -o /tmp/otela ./entry
```

Then, from the root of the
[opentela-hetero](https://github.com/Mahsuba/opentela-hetero) workspace,
`sh demo/run-demo.sh run4` starts 4 nodes on one PC and sends the same
jobs to an `off` head and a `strict` head (about 20 seconds).

To build the same idea in another system, sections 3 to 6 are the whole
recipe: add the fields, fill them, read the needs, apply the rule, then let
the normal picker choose.

## 9. What this design does not do

- It trusts each node's own note. Nothing checks that the note is true.
- Notes are not refreshed on a timer, so free memory can be old. `score`
  then picks a GPU that only looks free (measured in Week 7: 20 of 80 jobs
  finished, against 40 for ETH's shortest-queue picker).
- AMD GPUs report no generation through OpenTela, so a job with
  `Min-CC` never goes to them.
- A job is assumed to need one GPU, not several.
- There is no "lenient" mode where unknown counts as "yes".
- A Mac with Rosetta can run amd64 programs, but it reports `arm64`, so the
  filter refuses amd64 jobs for it.
