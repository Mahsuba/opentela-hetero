# OpenTela-Hetero Week 7: stand-in job runner with emulated GPU memory.
# GET (OpenTela's health check) gets 200. A POST is a job. If the job asks
# for memory, it takes hold_mib on ONE GPU with room for hold_s seconds;
# if no GPU has room the reply is 507. No real GPU work is done.
# Usage: python3 experiments/runner.py PORT NAME FREE_MIB,FREE_MIB...|-
import http.server
import json
import sys
import threading
import time

port, name = int(sys.argv[1]), sys.argv[2]
free = [] if sys.argv[3] == "-" else [int(x) for x in sys.argv[3].split(",")]
lock = threading.Lock()
print("runner", name, "port", port, "free_mib", free, flush=True)


class Handler(http.server.BaseHTTPRequestHandler):
    def send(self, code, reply):
        body = json.dumps(reply).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.send(200, {"backend": name})

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        job = json.loads(self.rfile.read(n) or b"{}")
        seq, mib = job.get("seq"), int(job.get("hold_mib", 0))
        gpu = None
        with lock:
            for i, f in enumerate(free):
                if mib > 0 and f >= mib:
                    free[i], gpu = f - mib, i
                    break
            left = list(free)
        if mib > 0 and gpu is None:
            print(time.time(), "seq", seq, "507 no GPU has room", left, flush=True)
            self.send(507, {"backend": name, "seq": seq, "error": "no GPU has room"})
            return
        print(time.time(), "seq", seq, "start gpu", gpu, left, flush=True)
        time.sleep(float(job.get("hold_s", 0)))
        if gpu is not None:
            with lock:
                free[gpu] += mib
        self.send(200, {"backend": name, "seq": seq, "gpu": gpu})

    def log_message(self, *args):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
