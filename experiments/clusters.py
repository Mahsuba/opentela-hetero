#!/usr/bin/env python3
# OpenTela-Hetero: turn experiments/clusters.json into the exact list of
# worker nodes, one line each (tab-separated). It stops if a saved profile
# changed, so every run uses the same hardware reports.
# Usage: python3 experiments/clusters.py NAME|all [clusters.json] [workloads.json]
import hashlib
import json
import sys

path = sys.argv[2] if len(sys.argv) > 2 else "experiments/clusters.json"
wpath = sys.argv[3] if len(sys.argv) > 3 else "experiments/workloads.json"
c = json.load(open(path))
names = [s["name"] for s in c["scenarios"]]
want = sys.argv[1] if len(sys.argv) > 1 else ""
if want != "all" and want not in names:
    sys.exit("usage: python3 experiments/clusters.py " + "|".join(names) + "|all")
taken = json.load(open(wpath))["h2"]["t4_taken_mib_per_gpu"]
same_as = {"mixed_gpu": taken["true"], "stale": taken["stale"]}


def stop(msg):
    sys.exit("STOP: " + msg)


rows = ["scenario\tworker\tseed\thttp_port\ttcp_port\tudp_port\trunner_port\tprofile\ttaken_mib_per_gpu"]
for s in c["scenarios"]:
    seeds = [w["seed"] for w in s["workers"]]
    if sorted(seeds) != [2, 3]:
        stop(s["name"] + ": worker seeds must be 2 and 3 (heads use the others)")
    for w in s["workers"]:
        p = w["profile"]
        if p == "live":
            if w["sha"] is not None:
                stop(s["name"] + "/" + w["name"] + ": live profile has no sha")
        else:
            got = hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
            if got != w["sha"]:
                stop(s["name"] + "/" + w["name"] + ": " + p + " changed (sha " + got + ")")
        if w["name"] == "t4" and s["name"] in same_as and w["taken_mib_per_gpu"] != same_as[s["name"]]:
            stop(s["name"] + "/t4: taken_mib_per_gpu differs from workloads.json")
        if want in ("all", s["name"]):
            n = w["seed"] - 1
            cells = [s["name"], w["name"], w["seed"], 8092 + 100 * n, 43905 + 10 * n,
                     59820 + 10 * n, 9000 + n, p, w["taken_mib_per_gpu"]]
            rows.append("\t".join(str(x) for x in cells))
# Print only after every check passed, so a STOP never leaves half a list.
print("\n".join(rows))
