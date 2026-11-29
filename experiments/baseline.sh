#!/bin/sh
# OpenTela-Hetero Week 7 Day 4: all baseline runs, 5 of each, nothing of ours
# that is being tested. H1: off (ETH routing, random pick) on same,
# mixed_arch, mixed_arch_real, mixed_gpu. H2: strict + random and
# strict + shortest-queue (ETH's two pickers) on mixed_gpu and stale.
# Run k of every setting is done before run k+1 of any. A finished run
# (it has SHA256SUMS) is skipped, so after a STOP just start it again.
# Usage, from the repo root: sh experiments/baseline.sh
set -u
b=results/raw/baseline
one() {
	[ -f "$5/SHA256SUMS" ] && { echo "already done: $5"; return 0; }
	sh experiments/run-one.sh "$@" || return 1
	sleep 3 # let the ports close before the next run
}
for k in 1 2 3 4 5; do
	for s in same mixed_arch mixed_arch_real mixed_gpu; do
		one h1 "$s" off random "$b/h1/$s/run$k" || exit 1
	done
	for p in random shortest-queue; do
		for s in mixed_gpu stale; do
			one h2 "$s" strict "$p" "$b/h2/$p/$s/run$k" || exit 1
		done
	done
done
echo "all 40 baseline runs saved in $b"
