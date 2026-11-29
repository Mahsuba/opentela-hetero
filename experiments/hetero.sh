#!/bin/sh
# OpenTela-Hetero Week 7 Day 5: all intervention runs, 5 of each. Same
# run-one.sh, jobs, clusters and order as baseline.sh; only the mode
# changes. H1: strict (our filter, then ETH's random pick) on same,
# mixed_arch, mixed_arch_real, mixed_gpu. H2: score (filter, then most free
# GPU memory; ties go to ETH's random pick) on mixed_gpu and stale.
# First 2 control runs: Day 4 settings on the new binary, to show the new
# code did not change them.
# A finished run (it has SHA256SUMS) is skipped, so after a STOP just start
# it again.
# Usage, from the repo root: sh experiments/hetero.sh
set -u
b=results/raw/hetero
one() {
	[ -f "$5/SHA256SUMS" ] && { echo "already done: $5"; return 0; }
	sh experiments/run-one.sh "$@" || return 1
	sleep 3 # let the ports close before the next run
}
one h1 mixed_gpu off random "$b/control/h1/off/mixed_gpu/run1" || exit 1
one h2 stale strict shortest-queue "$b/control/h2/shortest-queue/stale/run1" || exit 1
for k in 1 2 3 4 5; do
	for s in same mixed_arch mixed_arch_real mixed_gpu; do
		one h1 "$s" strict random "$b/h1/$s/run$k" || exit 1
	done
	for s in mixed_gpu stale; do
		one h2 "$s" score random "$b/h2/score/$s/run$k" || exit 1
	done
done
echo "all 32 runs (2 control + 30) saved in $b"
