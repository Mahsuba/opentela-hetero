#!/bin/sh
# OpenTela-Hetero: the five-minute demo (Week 8 Day 6). Same setup as
# demo/run-demo.sh (2 workers, 2 heads, one PC), but it stops after each
# step so it can be explained: baseline, discovery, propagation, decision,
# result. Usage, from the repo root: sh demo/five-minute.sh
# NOPAUSE=1 runs it without stopping. Needs /tmp/otela. Logs: /tmp/d8
set -u
w=/tmp/d8
bin=/tmp/otela
profile=$PWD/resourceprofiler-v1/examples/fixture-kaggle-t4x2.json
[ -f experiment/jobs.tsv ] || { echo "STOP: run me from the repo root"; exit 1; }
[ -x "$bin" ] || { echo "STOP: $bin not found, build it first"; exit 1; }
for p in 8092 8192 8292 8392 9001 9002; do
	curl -s -m 2 -o /dev/null "localhost:$p" && { echo "STOP: port $p busy, stop old nodes first"; exit 1; }
done

. demo/helpers.sh
. demo/five-minute-lib.sh
trap stop EXIT
trap 'exit 1' INT TERM

rm -rf "$w"
mkdir -p "$w"
export OF_SECURITY_REQUIRE_SIGNED_BINARY=false
h1=/ip4/127.0.0.1/tcp/43905/p2p/12D3KooWHHzSeKaY8xuZVzkLbKFfvNgPPeKhFBGrMbNzbm5akpqu
h4=/ip4/127.0.0.1/tcp/43935/p2p/12D3KooWE4qDcRrueTuRYWUdQZgcy7APZqBngVeXRt4Y6ytHizKV

echo "OpenTela-Hetero: five-minute demo"
echo "Question: if computers share what hardware they have, can OpenTela stop"
echo "sending jobs to machines that cannot run them, and what does it cost?"
echo
echo "Starting 4 OpenTela nodes on this PC: 2 workers that run jobs (rtx, t4)"
echo "and 2 heads that receive jobs (head-off = OpenTela as it is,"
echo "head-strict = with our hardware filter). Please wait about 10 seconds."
python3 experiment/backend.py 9001 rtx > "$w/runner-rtx.log" 2>&1 &
pids="$pids $!"
python3 experiment/backend.py 9002 t4 > "$w/runner-t4.log" 2>&1 &
pids="$pids $!"
OF_HETERO_PLACEMENT=off OF_PORT=8092 "$bin" start --mode standalone --seed 1 \
	--config-dir "$w/h1-cfg" --datadir "$w/h1-data" --tcpport 43905 --udpport 59820 \
	> "$w/head-off.log" 2>&1 &
pids="$pids $!"
wait_for "head-off" 60 up 8092 > /dev/null
OF_HETERO_PLACEMENT=strict OF_PORT=8392 "$bin" start --seed 4 \
	--config-dir "$w/h4-cfg" --datadir "$w/h4-data" --tcpport 43935 --udpport 59850 \
	--bootstrap.static "$h1" > "$w/head-strict.log" 2>&1 &
pids="$pids $!"
wait_for "head-strict" 60 up 8392 > /dev/null
OF_SERVICE_IDENTITY_GROUP=all OF_PORT=8192 "$bin" start --seed 2 \
	--config-dir "$w/w2-cfg" --datadir "$w/w2-data" --tcpport 43915 --udpport 59830 \
	--bootstrap.static "$h1,$h4" --service.name echo --service.port 9001 \
	> "$w/worker-rtx.log" 2>&1 &
pids="$pids $!"
OF_HETERO_PROFILE="$profile" OF_SERVICE_IDENTITY_GROUP=all OF_PORT=8292 "$bin" start --seed 3 \
	--config-dir "$w/w3-cfg" --datadir "$w/w3-data" --tcpport 43925 --udpport 59840 \
	--bootstrap.static "$h1,$h4" --service.name echo --service.port 9002 \
	> "$w/worker-t4.log" 2>&1 &
pids="$pids $!"
wait_for "head-off sees both workers" 120 workers 8092 > /dev/null
wait_for "head-strict sees both workers" 120 workers 8392 > /dev/null
echo "Ready."
pause

step "1. Baseline: OpenTela as it is (head-off)"
say "The job needs a GPU with compute capability 8.0 or newer."
say "Only rtx-worker can run it (RTX 5060 = 12.0, T4 = 7.5)."
say "Sending it 10 times to head-off:"
baseline 8092
pause

step "2. Capability discovery: each worker reads its own hardware"
discovery 8192 rtx-worker "read live from this PC"
discovery 8292 t4-worker "saved profile from Kaggle, this node is emulated"
pause

step "3. Propagation: the heads learn it through OpenTela's shared table"
say "No new sending code. What head-strict knows about the workers:"
seen 8392
pause

step "4. Decision: head-strict checks the hardware before it picks"
say "The same job (compute capability 8.0 or newer), sent once:"
decide 8392 - 8.0
say "A job nobody here can run (it needs an arm64 CPU):"
decide 8392 arm64 -
pause

step "5. Result: the same 50 jobs (5 kinds x 10) to both heads"
result
say "In Week 7 (20 runs, 4 cluster setups) the filter also gave 0 wrong placements."
say "Cost: about 1.5 microseconds per job with 10 nodes, and about 103 extra bytes"
say "in the record of a node with one GPU."
say "Limits: one PC; t4-worker is emulated from a real Kaggle capture; a 200 reply"
say "means the job was delivered, not that it ran on a GPU; the filter trusts"
say "what the nodes report. Code, data and report: github.com/Mahsuba/opentela-hetero"
pause
