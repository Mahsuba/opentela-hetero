# OpenTela-Hetero Week 7: send the fixed requests to one head, one output
# line per request. h1: one at a time. h2: all jobs of a round at the same
# time, wait for all answers, then the next round.
# Usage: python3 experiments/expand.py h1|h2 | python3 experiments/send.py h1|h2 PORT
import json
import sys
import threading
import time
import urllib.error
import urllib.request

part, port = sys.argv[1], int(sys.argv[2])
hold = {}
if part == "h2":
    j = json.load(open("experiments/workloads.json"))["h2"]["job"]
    hold = {"hold_mib": j["hold_mib"], "hold_s": j["hold_s"]}
need = {"arch": "Arch", "min_cc": "Min-CC", "min_free_mib": "Min-Free-MiB"}
lines = sys.stdin.read().splitlines()
cols = lines[0].split("\t")
reqs = [dict(zip(cols, line.split("\t"))) for line in lines[1:]]
out = {}


def send(r):
    hdr = {"X-Otela-Fallback": "2", "Content-Type": "application/json"}
    for k, v in need.items():
        if r[k] != "-":
            hdr["X-Otela-Need-" + v] = r[k]
    body = json.dumps(dict(hold, seq=int(r["seq"]))).encode()
    url = "http://localhost:%d/v1/service/echo/job" % port
    t = time.perf_counter()
    try:
        resp = urllib.request.urlopen(urllib.request.Request(url, body, hdr), timeout=30)
    except urllib.error.HTTPError as e:
        resp = e
    except OSError as e:
        out[r["seq"]] = ["ERR", "-", "-", "-", "-", "-", str(e)]
        return
    text = resp.read().decode(errors="replace")
    ms = "%.2f" % ((time.perf_counter() - t) * 1000)
    node = (resp.headers.get("X-Computing-Node") or "-")[:12]
    try:
        rep = json.loads(text)
    except ValueError:
        rep = {}
    got = [rep.get(k) for k in ("backend", "seq", "gpu")]
    out[r["seq"]] = [resp.getcode(), node] + ["-" if g is None else g for g in got] + [ms, text]


print("seq\tjob\tround\ttry\tstatus\tnode\tbackend\treply_seq\tgpu\tms\treply")
for rnd in sorted({int(r["round"]) for r in reqs}):
    batch = [r for r in reqs if int(r["round"]) == rnd]
    if part == "h1":
        for r in batch:
            send(r)
    else:
        ts = [threading.Thread(target=send, args=(r,)) for r in batch]
        [t.start() for t in ts]
        [t.join() for t in ts]
    for r in batch:
        cells = [r["seq"], r["job"], r["round"], r["try"]] + out[r["seq"]]
        print("\t".join(" ".join(str(c).split()) for c in cells), flush=True)
