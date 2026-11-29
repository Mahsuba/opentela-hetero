# OpenTela-Hetero Week 7: free GPU memory the stand-in runner starts with.
# live = read my PC's GPU now with nvidia-smi. A saved profile = its own
# numbers. Then TAKEN MiB is removed from each GPU (H2 "stale").
# Prints one number per GPU, comma-separated, or - for no GPU.
# Usage: python3 experiments/room.py live|PROFILE.json TAKEN
import json
import subprocess
import sys

src, taken = sys.argv[1], int(sys.argv[2])
if src == "live":
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.total,memory.used",
                          "--format=csv,noheader,nounits"], capture_output=True,
                         text=True, timeout=10, check=True).stdout
    gpus = [[int(x) for x in line.split(",")] for line in out.strip().splitlines()]
else:
    p = json.load(open(src))
    gpus = [[g["memory_total_mib"], g["memory_used_mib"]] for g in p["gpus"]]
free = [max(t - u - taken, 0) for t, u in gpus]
print(",".join(str(f) for f in free) or "-")
