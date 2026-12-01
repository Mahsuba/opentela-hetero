#!/bin/sh
# OpenTela-Hetero release candidate: every check, from a clean checkout.
# Usage, from the root of a FRESH clone of opentela-hetero:
#   ETH=/path/to/OpenTela sh release-candidate/check-all.sh
# ETH = a fresh clone of Mahsuba/OpenTela, branch hetero/capability-fields
# (default ../OpenTela). Needs Go 1.26 or newer, Python 3 with jsonschema,
# curl, and an NVIDIA GPU with nvidia-smi (live profile, demo rtx worker).
# Prints PASS or FAIL for each check. Output of each check: /tmp/rc-check/.
# Builds /tmp/otela and writes demo/runs/rc/ inside this clone.
set -u
ETH=${ETH:-../OpenTela}
base=4b6e90f # ETH's commit our branch starts from
log=/tmp/rc-check
rm -rf "$log"
mkdir -p "$log"
n=0 fails=0

check() { # check NAME FUNCTION: PASS if FUNCTION returns 0
	n=$((n + 1))
	if "$2" > "$log/$n.txt" 2>&1; then
		echo "PASS  $n. $1"
	else
		echo "FAIL  $n. $1  (details: $log/$n.txt)"
		fails=$((fails + 1))
	fi
}

clean_start() {
	[ -f experiments/run-one.sh ] || { echo "run me from the repo root"; return 1; }
	git status --porcelain | grep . && return 1
	[ "$(git -C "$ETH" branch --show-current)" = hetero/capability-fields ] || return 1
	git -C "$ETH" status --porcelain | grep . && return 1
	return 0
}

no_personal_paths() { # in code and scripts of both repos
	git grep -nE '/mnt/c|/home/|Users/user' -- '*.sh' '*.py' '*.go' '*.yml' \
		':!release-candidate/check-all.sh' && return 1
	git -C "$ETH" diff "$base"..HEAD | grep '^+' | grep -E '/mnt/c|/home/|Users/user' && return 1
	return 0
}

no_secrets() { # private keys, node tables, full GPU ids (only 2 fake ones)
	k='BEGIN [A-Z ]*PRIVATE KEY|CAESQ|"owner" *:'
	git grep -nE "$k" -- . ':!release-candidate/check-all.sh' && return 1
	git -C "$ETH" diff "$base"..HEAD | grep '^+' | grep -E "$k" && return 1
	git grep -hoE 'GPU-[0-9a-fA-F]{8}-[-0-9a-fA-F]+' | grep -v '1111-2222-3333-444455556666$' && return 1
	return 0
}

go_format() ( # ours clean; ETH files we changed are no worse than at base
	gofmt -l $(git ls-files '*.go') | grep . && exit 1
	cd "$ETH" || exit 1
	for f in $(git diff --name-only "$base"..HEAD -- '*.go'); do
		[ -z "$(gofmt -l "$f")" ] && continue
		git cat-file -e "$base:$f" 2>/dev/null && [ -n "$(git show "$base:$f" | gofmt -l)" ] && continue
		echo "not gofmt-clean: $f"
		exit 1
	done
)

go_workspace() { # vet + test every Go program in the workspace
	for m in resourceprofiler-v1 week5/day06 learning/resourceprofiler-v0 learning/week3-fabric; do
		echo "== $m"
		(cd "$m" && go vet ./... && go test -count=1 ./...) || return 1
	done
	for f in learning/*.go week5/day01/profiler/*.go week5/day02/profiler/*.go week5/day03/profiler/*.go; do
		go vet "$f" || { echo "vet failed: $f"; return 1; }
	done
	go vet week5/day05/profiler/*.go
}

python_and_shell() {
	for f in $(git ls-files '*.py'); do python3 -m py_compile "$f" || return 1; done
	for f in $(git ls-files '*.sh'); do sh -n "$f" || { echo "syntax: $f"; return 1; }; done
}

eth_vet_test_build() (
	cd "$ETH/src" || exit 1
	CGO_ENABLED=0 go vet ./internal/placement/ ./internal/platform/ ./internal/server/ || exit 1
	CGO_ENABLED=0 go test -count=1 ./... || exit 1
	CGO_ENABLED=0 go build -o /tmp/otela ./entry && ls -l /tmp/otela && sha256sum /tmp/otela
)

profiler_live() {
	(cd resourceprofiler-v1 && go build -o /tmp/rc-profiler .) || return 1
	/tmp/rc-profiler > "$log/live-profile.json" || return 1
	python3 resourceprofiler-v1/schema/validate.py resourceprofiler-v1/schema/schema.json \
		"$log/live-profile.json" resourceprofiler-v1/examples/*.json
}

raw_unchanged() {
	sh experiments/check-raw.sh results/raw
}

analysis_repeats() { # the scripts make exactly the committed numbers and figures
	python3 analysis/analyze.py && python3 analysis/figures.py || return 1
	git status --porcelain analysis figures | grep . && return 1
	return 0
}

demo_runs() { # off and strict heads, same jobs; strict must have 0 wrong
	sh demo/run-demo.sh rc || return 1
	s=demo/runs/rc/strict-check.txt
	cat "$s" demo/runs/rc/off-check.txt
	grep -q "^wrong placements .*: 0 of 40 jobs with needs$" "$s" &&
		grep -q "^fitting jobs refused .*: 0$" "$s" &&
		grep -q "^other replies .*: 0$" "$s" &&
		grep -q "^two-witness mismatches .*: 0$" "$s" &&
		! grep -q "^wrong placements .*: 0 of 40" demo/runs/rc/off-check.txt
}

echo "workspace $(git describe --always --dirty), OpenTela $(git -C "$ETH" describe --always --dirty 2>/dev/null) ($ETH)"
echo "$(go version 2>&1), $(python3 --version 2>&1), $(date -u +%Y-%m-%dT%H:%M:%SZ)"
check "clean checkouts (workspace, and OpenTela on hetero/capability-fields)" clean_start
check "no personal paths in code or scripts" no_personal_paths
check "no secrets (private keys, node tables, real GPU ids)" no_secrets
check "Go code is gofmt-formatted" go_format
check "workspace Go: vet and tests" go_workspace
check "Python compiles, shell scripts parse" python_and_shell
check "OpenTela: vet, all tests, build /tmp/otela" eth_vet_test_build
check "profiler: live reading and examples pass the schema" profiler_live
check "raw results unchanged since they were saved" raw_unchanged
check "analysis scripts remake the committed numbers and figures" analysis_repeats
check "demo: strict 0 of 40 wrong, off not 0" demo_runs
echo "$((n - fails)) of $n checks passed"
[ "$fails" -eq 0 ]
