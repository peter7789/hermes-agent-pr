"""
v2 benchmark: measures p99 latency under concurrent load.

The v1 bench used raw throughput (rps) as the metric, but for a
trivial `/` handler that returns in <1ms, the client-side
`ThreadPoolExecutor` becomes the bottleneck at concurrency=50
on this Windows Python build — both `HTTPServer` and
`ThreadingHTTPServer` cap at the same ~480 rps because the
GIL/socket overhead on the *client* dominates, not the server.

This v2 benchmark uses a handler that simulates real per-request
work (the proxy_to_upstream path is the main one) and measures
**p99 latency** at fixed concurrency. Threading should win by
flattening the queue: with serial server, p99 ≈ N * per_request,
with threaded server, p99 ≈ per_request.

Usage:
    python scripts/bench_threading_v2.py
"""
from __future__ import annotations

import http.client
import http.server
import json
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(r"D:\hermes-stack\repo\hermes-dashboard\src")
sys.path.insert(0, str(REPO))

N_REQS = 50
CONCURRENCY = 10
SIMULATED_WORK_MS = 30  # realistic for /data.json cache-miss + JSON serialize
PORT_SERIAL = 9270
PORT_THREADED = 9271
# Connection-reuse helps bypass Windows TIME_WAIT exhaustion when the
# serial server can't drain 20+ in-flight connections at once.
# (See notes: on Windows, the kernel briefly holds client ports in
# TIME_WAIT and can fail new connects with WinError 10061.)


class _FakeHandler(http.server.BaseHTTPRequestHandler):
    """Mimics a real handler that does ~20ms of work per request."""

    work_ms = SIMULATED_WORK_MS

    def do_GET(self):
        time.sleep(self.work_ms / 1000)
        body = b'{"ok":true,"size":100}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a, **k):
        pass


def _make_server(cls, port: int):
    cls.allow_reuse_address = True
    return cls(("127.0.0.1", port), _FakeHandler)


def start_server(server_cls, port: int) -> tuple[threading.Thread, object]:
    srv = _make_server(server_cls, port)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    # wait for ready
    deadline = time.time() + 5
    while time.time() < deadline:
        try:
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
            c.request("GET", "/")
            c.getresponse().read()
            c.close()
            return t, srv
        except Exception:
            time.sleep(0.1)
    raise RuntimeError(f"server on :{port} never became ready")


def hammer(port: int, conc: int, n: int) -> list:
    """
    Threaded client. Uses ThreadPoolExecutor + http.client. Limited to
    small N to avoid Windows TIME_WAIT exhaustion (the kernel briefly
    holds every closed client port and can refuse new connects).
    """
    def one():
        t0 = time.perf_counter()
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        try:
            c.request("GET", "/")
            r = c.getresponse()
            r.read()
        finally:
            c.close()
        return time.perf_counter() - t0

    with ThreadPoolExecutor(max_workers=conc) as p:
        return list(p.map(lambda _: one(), range(n)))


def main() -> int:
    print(f"=== threading benchmark v2 (latency-focused) ===")
    print(f"work={SIMULATED_WORK_MS}ms/req  requests={N_REQS}  concurrency={CONCURRENCY}\n")

    _, s_serial = start_server(http.server.HTTPServer, PORT_SERIAL)
    serial_lat = hammer(PORT_SERIAL, CONCURRENCY, N_REQS)
    serial_p99 = statistics.quantiles(serial_lat, n=100)[98] * 1000
    print(f"HTTPServer (serial)         "
          f"p50={statistics.median(serial_lat)*1000:6.1f}ms  "
          f"p99={serial_p99:6.1f}ms  "
          f"min={min(serial_lat)*1000:6.1f}ms  "
          f"max={max(serial_lat)*1000:6.1f}ms")
    s_serial.shutdown()

    _, s_thr = start_server(http.server.ThreadingHTTPServer, PORT_THREADED)
    thr_lat = hammer(PORT_THREADED, CONCURRENCY, N_REQS)
    thr_p99 = statistics.quantiles(thr_lat, n=100)[98] * 1000
    print(f"ThreadingHTTPServer         "
          f"p50={statistics.median(thr_lat)*1000:6.1f}ms  "
          f"p99={thr_p99:6.1f}ms  "
          f"min={min(thr_lat)*1000:6.1f}ms  "
          f"max={max(thr_lat)*1000:6.1f}ms")
    s_thr.shutdown()

    speedup_p99 = serial_p99 / thr_p99 if thr_p99 else float("inf")
    print(f"\np99 latency reduction: {speedup_p99:.2f}x")
    print(f"  (serial p99 ≈ N*work/CONCURRENCY = {N_REQS*SIMULATED_WORK_MS/CONCURRENCY:.0f}ms expected; "
          f"threaded p99 ≈ work+overhead = {SIMULATED_WORK_MS}ms expected)")

    out = {
        "v": 2,
        "n_reqs": N_REQS,
        "concurrency": CONCURRENCY,
        "simulated_work_ms": SIMULATED_WORK_MS,
        "serial": {
            "p50_ms": round(statistics.median(serial_lat) * 1000, 2),
            "p99_ms": round(serial_p99, 2),
            "min_ms": round(min(serial_lat) * 1000, 2),
            "max_ms": round(max(serial_lat) * 1000, 2),
        },
        "threaded": {
            "p50_ms": round(statistics.median(thr_lat) * 1000, 2),
            "p99_ms": round(thr_p99, 2),
            "min_ms": round(min(thr_lat) * 1000, 2),
            "max_ms": round(max(thr_lat) * 1000, 2),
        },
        "p99_latency_reduction": round(speedup_p99, 2),
    }
    Path(__file__).with_name("bench_threading_v2_result.json").write_text(
        json.dumps(out, indent=2)
    )
    print(f"\n  -> wrote bench_threading_v2_result.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
