#!/bin/sh
# OpenTela-Hetero Week 7: one run = 1 head + the 2 workers of one scenario
# (experiments/clusters.json) + their stand-in runners, all on this PC.
# Sends the fixed requests, saves raw outputs, stops everything.
# Usage, from the repo root: sh experiments/run-one.sh h1|h2 SCENARIO MODE POLICY OUT
# MODE = off, strict or score (OF_HETERO_PLACEMENT), POLICY = ETH --lb-policy.
# ETH = path of the OpenTela checkout, only written into run-info.txt
# (default ../OpenTela).
set -u
[ $# -eq 5 ] || { echo "usage: sh experiments/run-one.sh h1|h2 SCENARIO MODE POLICY OUT"; exit 2; }
part=$1 scenario=$2 mode=$3 policy=$4 out=$5
w=/tmp/w7
bin=/tmp/otela
[ -f experiments/clusters.json ] || { echo "STOP: run me from the repo root"; exit 1; }
[ -x "$bin" ] || { echo "STOP: $bin not found, build it first"; exit 1; }
[ -e "$out" ] && { echo "STOP: $out already exists"; exit 1; }
for p in 8092 8192 8292 9001 9002; do
	curl -s -m 2 -o /dev/null "localhost:$p" && { echo "STOP: port $p busy, stop old nodes first"; exit 1; }
done
rows=$(python3 experiments/clusters.py "$scenario") || exit 1

. demo/helpers.sh
trap stop EXIT
trap 'exit 1' INT TERM

# ready PORT: the head's table shows 2 echo workers, each with hardware.
ready() {
	curl -s -m 2 "localhost:$1/v1/dnt/table" | python3 -c '
import json, sys
try:
    t = json.load(sys.stdin)
except ValueError:
    t = {}
n = sum(1 for p in t.values() if any(s.get("name") == "echo" for s in p.get("service") or [])
        and (p.get("hardware") or {}).get("cpu_arch"))
sys.exit(0 if n == 2 else 1)'
}

rm -rf "$w"
mkdir -p "$w" "$out"
echo "$rows" > "$out/workers.tsv"
{
	echo "part: $part"
	echo "scenario: $scenario"
	echo "mode: $mode"
	echo "policy: $policy"
	echo "started: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
} > "$out/run-info.txt"
export OF_SECURITY_REQUIRE_SIGNED_BINARY=false
h1=/ip4/127.0.0.1/tcp/43905/p2p/12D3KooWHHzSeKaY8xuZVzkLbKFfvNgPPeKhFBGrMbNzbm5akpqu
tab=$(printf '\t')

OF_HETERO_PLACEMENT=$mode OF_PORT=8092 "$bin" start --mode standalone --seed 1 \
	--config-dir "$w/h1-cfg" --datadir "$w/h1-data" --tcpport 43905 --udpport 59820 \
	--lb-policy "$policy" > "$w/head.log" 2>&1 &
pids="$pids $!"
wait_for "head (port 8092)" 60 up 8092

while IFS="$tab" read -r sc name seed http tcp udp rport profile taken; do
	[ "$sc" = scenario ] && continue
	room=$(python3 experiments/room.py "$profile" "$taken" < /dev/null) || exit 1
	python3 experiments/runner.py "$rport" "$name" "$room" > "$out/runner-$name.log" 2>&1 &
	pids="$pids $!"
	extra=""
	[ "$profile" = live ] || extra="OF_HETERO_PROFILE=$PWD/$profile"
	env $extra OF_SERVICE_IDENTITY_GROUP=all OF_PORT="$http" "$bin" start --seed "$seed" \
		--config-dir "$w/w$seed-cfg" --datadir "$w/w$seed-data" --tcpport "$tcp" --udpport "$udp" \
		--bootstrap.static "$h1" --service.name echo --service.port "$rport" \
		> "$w/worker-$name.log" 2>&1 &
	pids="$pids $!"
done <<EOF
$rows
EOF
wait_for "head sees 2 echo workers with hardware" 120 ready 8092

table 8092 > "$out/table.txt"
python3 experiments/expand.py "$part" | python3 experiments/send.py "$part" 8092 > "$out/requests.tsv"
{
	echo "ended: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
	echo "otela sha256: $(sha256sum "$bin" | cut -c1-16)"
	echo "ETH code: $(git -C "${ETH:-../OpenTela}" describe --always --dirty 2>/dev/null || echo unknown)"
	echo "workspace: $(git describe --always --dirty)"
	echo "requests sha256: $(python3 experiments/expand.py "$part" | sha256sum | cut -c1-16)"
	echo "filter log lines: $(grep -o 'hetero strict' "$w/head.log" | wc -l)"
	echo "retry log lines: $(grep -o 'retrying' "$w/head.log" | wc -l)"
} >> "$out/run-info.txt"
stop
want=$(python3 experiments/expand.py "$part" | wc -l)
got=$(wc -l < "$out/requests.tsv")
[ "$got" -eq "$want" ] || { echo "STOP: $out/requests.tsv has $got of $want lines"; exit 1; }
# Fingerprints only for a complete run; check-raw.sh uses them later.
(cd "$out" && sha256sum workers.tsv table.txt requests.tsv runner-*.log run-info.txt > SHA256SUMS)
echo "saved $out ($got of $want lines)"
