# OpenTela-Hetero: helpers for demo/five-minute.sh (it loads this file
# after demo/helpers.sh). Worker ids are shown as rtx-worker / t4-worker.

names() { sed -e 's/12D3KooWKRyz[1-9A-Za-z]*/rtx-worker/g' -e 's/12D3KooWB1b3[1-9A-Za-z]*/t4-worker/g'; }
say() { echo "$*"; }
step() { echo; echo "=== $1"; }
pause() { [ "${NOPAUSE:-}" = 1 ] || { printf '\n[Enter] '; read -r _; }; }

# send PORT ARCH CC: one echo job (- = no need); prints the HTTP status.
send() {
	port=$1 arch=$2 cc=$3
	set -- -H "X-Otela-Fallback: 2"
	[ "$arch" != "-" ] && set -- "$@" -H "X-Otela-Need-Arch: $arch"
	[ "$cc" != "-" ] && set -- "$@" -H "X-Otela-Need-Min-CC: $cc"
	rm -f "$w/h" "$w/b"
	curl -s -m 10 -D "$w/h" -o "$w/b" -w '%{http_code}' -X POST "$@" \
		--data '{}' "http://localhost:$port/v1/service/echo/test"
}
# worker: which worker ran the last job (from the X-Computing-Node header).
worker() { grep -i '^x-computing-node:' "$w/h" | cut -d' ' -f2 | tr -d '\r' | names; }

# baseline PORT: the cc 8.0 job 10 times; only rtx-worker fits it.
baseline() {
	bad=0 i=1
	while [ "$i" -le 10 ]; do
		s=$(send "$1" - 8.0)
		who=$(worker)
		if [ "$s" = 200 ] && [ "$who" = rtx-worker ]; then mark=ok
		else mark="WRONG (T4 has only 7.5)"; bad=$((bad + 1)); fi
		[ "$s" = 200 ] || mark="unexpected reply $s"
		printf '  try %2d -> %s  %s\n' "$i" "$who" "$mark"
		i=$((i + 1))
	done
	say "Wrong: $bad of 10. OpenTela's default router picks at random among"
	say "the workers that offer the service. It does not read their hardware."
}

# discovery PORT NAME NOTE: what that node reports about itself (/v1/self).
discovery() {
	curl -s -m 2 "localhost:$1/v1/self" | python3 -c '
import json, sys
h = json.load(sys.stdin)["hardware"]
print("  %s (%s)" % (sys.argv[1], sys.argv[2]))
print("    CPU: %s   GPU status: %s   read at: %s" % (h.get("cpu_arch"), h.get("gpu_status"), h.get("collected_at")))
for g in h.get("gpus") or []:
    print("    GPU: %s, compute capability %s, %d MiB (%d used)" % (g["name"], g.get("compute_capability"), g["total_memory"], g["used_memory"]))' "$2" "$3"
}

# seen PORT: the workers as that head sees them in its node table.
seen() {
	curl -s -m 2 "localhost:$1/v1/dnt/table" | python3 -c '
import json, sys
for k, p in sorted(json.load(sys.stdin).items()):
    if not any(s.get("name") == "echo" for s in p.get("service") or []):
        continue
    h = p["hardware"]
    g = ["%s cc %s" % (x["name"], x.get("compute_capability")) for x in h.get("gpus") or []]
    print("  %s: CPU %s, %s" % (k[1:], h.get("cpu_arch"), ", ".join(g)))' | names
}

# decide PORT ARCH CC: one job to head-strict, then why it decided so.
decide() {
	n=$(grep -c 'hetero strict' "$w/head-strict.log")
	s=$(send "$1" "$2" "$3")
	if [ "$s" = 200 ]; then
		say "  -> ran on $(worker)"
		sleep 1
		say "  head-strict's log says:"
		grep 'hetero strict' "$w/head-strict.log" | tail -n +$((n + 1)) | sed 's/.*kept/    kept/' | names
	else
		say "  -> refused ($s). The reply says:"
		python3 -c '
import json, sys
b = json.load(open(sys.argv[1]))
print("    " + b.get("error", ""))
for k, v in sorted(b.get("refused", {}).items()):
    print("    %s: %s" % (k, v))' "$w/b" | names
	fi
}

# result: 50 jobs to each head, marked by demo/check.sh, then a summary.
result() {
	sh experiment/run-jobs.sh 8092 10 > "$w/off.tsv"
	sh experiment/run-jobs.sh 8392 10 > "$w/strict.tsv"
	sh demo/check.sh "$w/off.tsv" > "$w/off-check.txt"
	sh demo/check.sh "$w/strict.tsv" > "$w/strict-check.txt"
	say "head-off (OpenTela as it is):"
	head -6 "$w/off-check.txt" | sed 's/^/  /'
	say "head-strict (with the hardware filter):"
	head -6 "$w/strict-check.txt" | sed 's/^/  /'
	wrong() { sed -n 's/^wrong placements.*: \([0-9]* of [0-9]*\).*/\1/p' "$1"; }
	last() { sed -n "s/^$2.*: //p" "$1"; }
	for f in "$w/off-check.txt" "$w/strict-check.txt"; do
		[ "$(last "$f" other)$(last "$f" two-witness)" = 00 ] || say "CHECK: odd replies in $f"
	done
	step "In short"
	say "Jobs with needs that went to a worker whose hardware can't run them:"
	say "  OpenTela as it is:        $(wrong "$w/off-check.txt")"
	say "  with the hardware filter: $(wrong "$w/strict-check.txt")"
	say "  jobs refused although a worker could run them: $(last "$w/strict-check.txt" fitting)"
}
