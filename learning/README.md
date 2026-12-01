# Learning files (the first weeks)

These are my practice files from the start of the project, before I worked
on OpenTela's real code: terminal notes, Go basics, a first resource
profiler, and small simulations of messages, heartbeats, gossip and CRDTs.

They show how the project grew. They are **not** part of the OpenTela-Hetero
result, and nothing else in the repository uses them.

They lived in the repository root until Week 8 Day 4, when they were moved
here so the root shows only the final work. The Go files were also
formatted with `gofmt` at that time (blank lines and spaces only).

| Topic | Files |
|---|---|
| Terminal and first notes | `Day 1 — OpenTela-Hetero.txt`, `terminal-practice.md`, `week1-glossary.md` |
| Go basics | `hello.go`, `variables.go`, `loops.go`, `slices.go`, `maps.go`, `functions.go`, `errors.go`, `week1-review.go`, `node.go`, `node_json.go` |
| First resource profiler | `resourceprofiler-v0/` (replaced by `resourceprofiler-v1/` in the root) |
| Distributed systems | `distributed-01.md`, `message_sim.go`, `heartbeat_sim.go`, `learning_heartbeat.md`, `gossip_sim.go`, `staleness-diagram.md`, `crdt.md`, `crdt-notes.md` |
| Tiny fabric simulation | `week3-fabric/` |

Each loose `.go` file is its own small program, for example
`go run learning/hello.go`.
