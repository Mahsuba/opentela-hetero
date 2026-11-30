# OpenTela-Hetero Week 7 (H3 cost): how long one nvidia-smi reading takes.
# eth = the reading OpenTela already does (platform/gpu.go:19). ours = the
# extra reading our code adds for compute capability (capability.go:60-61).
# 20 of each, taking turns. Prints one TSV line per call, no GPU output.
# Usage: python3 experiments/nvsmi-time.py > results/raw/cost/nvidia-smi.tsv
import subprocess
import time

ask = {
    "eth": ["--query-gpu=name,memory.total,memory.used", "--format=csv,noheader,nounits"],
    "ours": ["--query-gpu=name,compute_cap", "--format=csv,noheader"],
}
print("try\treading\tms\texit_code")
for t in range(1, 21):
    for name, args in ask.items():
        start = time.perf_counter()
        done = subprocess.run(["nvidia-smi"] + args, capture_output=True, timeout=10)
        ms = (time.perf_counter() - start) * 1000
        print("%d\t%s\t%.1f\t%d" % (t, name, ms, done.returncode), flush=True)
