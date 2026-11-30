# OpenTela-Hetero Week 7 Day 6: turn the saved raw runs into tables.
# Reads only results/raw/ and experiments/workloads.json, writes
# analysis/*.csv and analysis/summary.txt. Every row names its run folder.
# Usage, from the repo root: python3 analysis/analyze.py
import ast
import csv
import glob
import json
import os
import re
import statistics
import sys

RAW = "results/raw"
JOBS = {j["name"]: j for j in json.load(open("experiments/workloads.json"))["h1"]["jobs"]}
lines = []


def say(text):
    lines.append(text)
    print(text)


def runs(pattern):
    return sorted(os.path.dirname(f) for f in glob.glob(RAW + "/" + pattern + "/SHA256SUMS"))


def requests(run):
    with open(run + "/requests.tsv") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def table(run):
    """Node id (12 chars) -> (cpu_arch, gpu_status, gpus) as the head saw it."""
    t = {}
    for line in open(run + "/table.txt"):
        m = re.match(r"(\S+) \[.*?\] (\S+) (\S+) (\[.*\])$", line.strip())
        if not m:
            sys.exit("STOP: cannot read %s/table.txt: %s" % (run, line))
        arch, status = [None if v == "None" else v for v in m.group(2, 3)]
        t[m.group(1)] = (arch, status, ast.literal_eval(m.group(4)))
    return t


def cc(text):
    m = re.fullmatch(r"([0-9]+)\.([0-9]+)", text or "")
    return m and (int(m.group(1)), int(m.group(2)))


def gpu_fits(job, gpu, use_cc=True, use_mem=True):
    name, total, used, gpu_cc = gpu
    if use_cc and job["min_cc"] and not (cc(gpu_cc) and cc(gpu_cc) >= cc(job["min_cc"])):
        return False
    need = job["min_free_mib"] or 0
    if use_mem and need > 0 and (used < 0 or total - used < need):
        return False
    return True


def reason(job, node):
    """Python copy of placement.Compatible: "" = fits, else the router's reason."""
    arch, status, gpus = node
    if job["arch"] and not arch:
        return "cpu_arch unknown"
    if job["arch"] and arch != job["arch"]:
        return "cpu_arch %s, job wants %s" % (arch, job["arch"])
    if not job["min_cc"] and not job["min_free_mib"]:
        return ""
    if status != "ok":
        return "no GPU" if status == "none_found" else "gpu_status unknown"
    if any(gpu_fits(job, g) for g in gpus):
        return ""
    return "no GPU meets min_cc and min_free_mib"


def detail(job, node):
    """The hardware detail that made a node unfit (RQ4)."""
    why = reason(job, node)
    if why.startswith("cpu_arch"):
        return "cpu_arch"
    if why != "no GPU meets min_cc and min_free_mib":
        return "gpu_status"
    no_cc = not any(gpu_fits(job, g, use_mem=False) for g in node[2])
    no_mem = not any(gpu_fits(job, g, use_cc=False) for g in node[2])
    return {(True, False): "compute_capability", (False, True): "free_memory"}.get((no_cc, no_mem), "cc_and_memory")


def info(run):
    return dict(line.rstrip("\n").split(": ", 1) for line in open(run + "/run-info.txt"))


def same_node_and_runner(run, rows):
    """Two witnesses: the node id OpenTela names and the runner that replied."""
    done = [r for r in rows if r["status"] != "503"]
    pairs = {(r["node"], r["backend"]) for r in done}
    if len({p[0] for p in pairs}) != len(pairs) or len({p[1] for p in pairs}) != len(pairs) \
            or any(r["reply_seq"] != r["seq"] for r in done):
        sys.exit("STOP: node and runner disagree in " + run)


def write(name, cols, rows):
    with open("analysis/" + name, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        w.writerows(rows)


def day(run):
    return "day4" if "/baseline/" in run else "day5"


def better(a, b):
    """Frozen rule: every run of a beats every run of b (ranges do not overlap)."""
    return min(a) > max(b)


def span(values):
    return "%g" % values[0] if min(values) == max(values) else "%g-%g" % (min(values), max(values))


# ---- H1: wrong placements and false refusals (answer key = each run's own table)
h1, details, ms = [], {}, {}
for run in runs("baseline/h1/*/run*") + runs("hetero/h1/*/run*") + runs("hetero/control/h1/*/*/run*"):
    i, t, rows = info(run), table(run), requests(run)
    same_node_and_runner(run, rows)
    n = {k: 0 for k in ("tries", "delivered", "refused", "wrong", "avoidable", "false_refusals", "nobody_fits",
                         "reasons_checked")}
    chance = 0.0
    for r in rows:
        job = JOBS[r["job"]]
        unfit = {nid: reason(job, hw) for nid, hw in t.items() if reason(job, hw)}
        if r["job"] != "any":
            n["tries"] += 1
            n["nobody_fits"] += len(unfit) == len(t)
            chance += len(unfit) / len(t)
            ms.setdefault((day(run), i["mode"], i["scenario"], r["status"], os.path.dirname(run)), []).append(float(r["ms"]))
        if r["status"] == "200":
            n["delivered"] += 1
            n["wrong"] += r["node"] in unfit
            n["avoidable"] += r["node"] in unfit and len(unfit) < len(t)
        elif r["status"] == "503":
            n["refused"] += 1
            n["false_refusals"] += len(unfit) < len(t)
            said = json.loads(r["reply"])["refused"]
            if {k[:12]: v for k, v in said.items()} != unfit:
                sys.exit("STOP: the router's reasons differ from the answer key in %s seq %s" % (run, r["seq"]))
            n["reasons_checked"] += len(said)
        if i["mode"] == "strict" and unfit:
            kind = "nobody_fit" if len(unfit) == len(t) else "steered"
            for nid in unfit:
                key = (i["scenario"], detail(job, t[nid]), kind)
                details[key] = details.get(key, 0) + 1
    h1.append([run, day(run), i["mode"], i["scenario"], run[-1], n["tries"], n["delivered"], n["refused"],
               n["wrong"], n["avoidable"], n["false_refusals"], n["nobody_fits"], "%.1f" % chance, n["reasons_checked"]])
write("h1-runs.csv", ["run_folder", "day", "mode", "cluster", "run", "tries_with_needs", "delivered_200",
                      "refused_503", "wrong_placements", "wrong_but_other_fit", "false_refusals", "tries_nobody_fits",
                      "chance_wrong", "router_reasons_checked"], h1)
write("h1-details.csv", ["cluster", "detail", "kind", "node_refusals", "from"],
      [[c, d, k, v, RAW + "/hetero/h1/%s/run1-5" % c] for (c, d, k), v in sorted(details.items())])


# ---- H2: jobs finished (200) of 80; 507 = the runner had no room
H2 = json.load(open("experiments/workloads.json"))["h2"]
h2 = []
for run in runs("baseline/h2/*/*/run*") + runs("hetero/h2/*/*/run*") + runs("hetero/control/h2/*/*/run*"):
    i, rows = info(run), requests(run)
    same_node_and_runner(run, rows)
    room = 0  # jobs both runners could hold at once, from the free MiB each runner started with
    for log in glob.glob(run + "/runner-*.log"):
        free = ast.literal_eval(open(log).readline().split(" free_mib ")[1])
        room += sum(f // H2["job"]["hold_mib"] for f in free)
    sent = [r["backend"] for r in rows]
    ok = [r["backend"] for r in rows if r["status"] == "200"]
    full = sum(r["status"] == "507" for r in rows)
    picker = "score" if i["mode"] == "score" else i["policy"]
    reports = {"mixed_gpu": "true", "stale": "stale"}[i["scenario"]]
    h2.append([run, day(run), picker, reports, run[-1], len(rows), len(ok), full, len(rows) - len(ok) - full,
               sent.count("rtx"), sent.count("t4"), ok.count("rtx"), ok.count("t4"),
               H2["rounds"] * min(H2["jobs_per_round"], room)])
write("h2-runs.csv", ["run_folder", "day", "picker", "reports", "run", "jobs", "finished_200", "no_room_507",
                      "other", "sent_rtx", "sent_t4", "finished_rtx", "finished_t4", "most_possible"], h2)


# ---- Time per request as the sender measured it (H1 jobs with needs)
lat = []
for (d, mode, cluster, status, folder), v in sorted(ms.items()):
    lat.append([d, mode, cluster, status, len(v), "%.2f" % statistics.median(v),
                "%.2f" % statistics.quantiles(v, n=10)[8], folder + "/run*"])
write("time-per-request.csv", ["day", "mode", "cluster", "reply", "requests", "median_ms", "p90_ms", "from"], lat)


# ---- H3 cost (raw files from experiments/nvsmi-time.py and the Go benchmark)
cost = []
bench = RAW + "/cost/filter-bench.txt"
smi = RAW + "/cost/nvidia-smi.tsv"
if os.path.exists(bench) and os.path.exists(smi):
    ns = {}
    for line in open(bench):
        m = re.match(r"BenchmarkHeteroFilter/nodes=(\d+)\S*\s+\d+\s+([\d.]+) ns/op", line)
        if m:
            ns.setdefault(int(m.group(1)), []).append(float(m.group(2)))
    for n, v in sorted(ns.items()):
        cost.append(["filter time, %d nodes" % n, "%.1f" % (statistics.median(v) / 1000), "us", len(v), bench])
    with open(smi) as f:
        calls = list(csv.DictReader(f, delimiter="\t"))
    if any(c["exit_code"] != "0" for c in calls):
        sys.exit("STOP: an nvidia-smi call failed in " + smi)
    for name in ("eth", "ours"):
        v = [float(c["ms"]) for c in calls if c["reading"] == name]
        cost.append(["nvidia-smi reading, " + name, "%.1f" % statistics.median(v), "ms", len(v), smi])
for cluster in ("same", "mixed_arch", "mixed_arch_real", "mixed_gpu"):
    off = statistics.median(ms[("day4", "off", cluster, "200", RAW + "/baseline/h1/" + cluster)])
    on = statistics.median(ms[("day5", "strict", cluster, "200", RAW + "/hetero/h1/" + cluster)])
    cost.append(["extra time per delivered request, strict minus off, " + cluster, "%.2f" % (on - off), "ms",
                 "-", "time-per-request.csv"])
added = {}  # bytes our 4 fields add to a node record, Go JSON field names, empty fields left out
for run in runs("hetero/h1/*/run1"):
    for nid, (arch, status, gpus) in table(run).items():
        size = len(',"cpu_arch":"%s","gpu_status":"%s","collected_at":"2026-01-01T00:00:00Z"' % (arch, status))
        size += sum(len(',"compute_capability":"%s"' % g[3]) for g in gpus if g[3])
        added["%s %s, %d GPU" % (arch, status, len(gpus))] = (size, run + "/table.txt")
for kind, (size, src) in sorted(added.items()):
    cost.append(["bytes added to a node record: " + kind, size, "bytes", "-", src])
write("cost.csv", ["what", "value", "unit", "samples", "from"], cost)


# ---- Summary: the numbers above, checked against the frozen "Wrong if" rules
say("OpenTela-Hetero Week 7 summary. Made by analysis/analyze.py from %s; do not edit by hand." % RAW)
say("\nH1 wrong placements of 80 tries with needs (5 runs each; chance = coin flip between the 2 workers)")
say("%-16s %-8s %-7s %-8s %s" % ("cluster", "off", "chance", "strict", "strict false refusals"))
h1_ok = True
rows1 = [dict(zip(["d", "mode", "cluster"], r[1:4]), wrong=r[8], false=r[10], chance=r[12]) for r in h1]
for c in ("same", "mixed_arch", "mixed_arch_real", "mixed_gpu"):
    off = [int(r["wrong"]) for r in rows1 if (r["d"], r["mode"], r["cluster"]) == ("day4", "off", c)]
    on = [int(r["wrong"]) for r in rows1 if (r["mode"], r["cluster"]) == ("strict", c)]
    false = [int(r["false"]) for r in rows1 if (r["mode"], r["cluster"]) == ("strict", c)]
    chance = [r["chance"] for r in rows1 if r["cluster"] == c][0]
    h1_ok = h1_ok and max(on) == 0 and max(false) == 0 and (c == "same" or better(off, on))
    say("%-16s %-8s %-7s %-8s %s" % (c, span(off), chance, span(on), span(false)))
say("router reasons compared with the answer key: %d, all equal" % sum(r[13] for r in h1))
say("H1 by the frozen rule: " + ("holds" if h1_ok else "WRONG"))

say("\nH2 jobs finished of 80 (5 runs each)")
fin = {}
for r in h2:
    if r[1] == ("day5" if r[2] == "score" else "day4"):
        fin.setdefault((r[2], r[3]), []).append(r[6])
        fin.setdefault(("most possible", r[3]), []).append(r[13])
for p in ("random", "shortest-queue", "score", "most possible"):
    say("%-16s true %-7s stale %s" % (p, span(fin[(p, "true")]), span(fin[(p, "stale")])))
t_ok = better(fin[("score", "true")], fin[("random", "true")]) and better(fin[("score", "true")], fin[("shortest-queue", "true")])
s_ok = better(fin[("shortest-queue", "stale")], fin[("score", "stale")])
say("true: score beats both baselines in every run: %s. stale: score below shortest-queue in every run: %s" % (t_ok, s_ok))
say("random vs shortest-queue, true: %s" % ("different" if better(fin[("shortest-queue", "true")], fin[("random", "true")]) else "ranges overlap, no difference"))
say("H2 by the frozen rule: " + ("holds" if t_ok and s_ok else "WRONG"))

say("\nRQ4 node refusals by detail (strict, 5 runs): steered = another node fitted, so the job moved")
for (c, d, k), v in sorted(details.items()):
    say("%-16s %-19s %-11s %d" % (c, d, k, v))

say("\nH3 cost (limits frozen in experiments/hypotheses.md)")
for what, value, unit, n, src in cost:
    say("%s: %s %s" % (what, value, unit))
limits = {"filter time, 1000 nodes": 1000, "nvidia-smi reading, ours": 500}
checks = [float(v) < limits[w] for w, v, *_ in cost if w in limits]
checks += [float(v) < 1 for w, v, *_ in cost if w.startswith("extra time")]
say("H3 by the frozen rule: " + ("not measured yet" if len(checks) < 6 else "holds" if all(checks) else "WRONG"))
open("analysis/summary.txt", "w").write("\n".join(lines) + "\n")
