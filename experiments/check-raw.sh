#!/bin/sh
# OpenTela-Hetero Week 7: check that saved raw runs were not changed by hand.
# For every run folder under DIR: the fingerprints in SHA256SUMS still match,
# no file was added, requests.tsv has every request, no private node data.
# Usage, from the repo root: sh experiments/check-raw.sh DIR
set -u
dir=${1:-}
[ -d "$dir" ] || { echo "usage: sh experiments/check-raw.sh DIR"; exit 2; }
bad=0 n=0
for f in $(find "$dir" -name SHA256SUMS | sort); do
	r=${f%/SHA256SUMS}
	n=$((n + 1))
	(cd "$r" && sha256sum --quiet -c SHA256SUMS) || { echo "CHANGED: $r"; bad=1; }
	ls "$r" | grep -vx SHA256SUMS | sort > /tmp/check-ls
	awk '{print $2}' "$f" | sort > /tmp/check-sums
	cmp -s /tmp/check-ls /tmp/check-sums || { echo "FILES ADDED OR REMOVED: $r"; bad=1; }
	part=$(sed -n 's/^part: //p' "$r/run-info.txt")
	want=$(python3 experiments/expand.py "$part" | wc -l)
	got=$(wc -l < "$r/requests.tsv")
	[ "$got" -eq "$want" ] || { echo "MISSING LINES: $r ($got of $want)"; bad=1; }
done
for f in $(find "$dir" -name run-info.txt | sort); do
	[ -f "${f%/run-info.txt}/SHA256SUMS" ] || { echo "UNFINISHED (delete it and run again): ${f%/run-info.txt}"; bad=1; }
done
grep -rlE "owner|hostname|Genie" "$dir" && { echo "PRIVATE DATA FOUND in the files above"; bad=1; }
[ "$n" -gt 0 ] || { echo "no runs found"; bad=1; }
[ "$bad" -eq 0 ] && echo "OK: $n runs, fingerprints match, no files added, all requests saved, no private data"
exit "$bad"
