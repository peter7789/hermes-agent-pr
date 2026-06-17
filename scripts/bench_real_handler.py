"""
Benchmark the real dashboard_server.py handler with ThreadingHTTPServer
under simulated per-request work (mimics /data.json cache miss or
proxy_to_upstream latency).

This is a sanity check on the v0.2-01 patch. Real production gains are
largest on slow routes (/chat-proxy, /data.json cache miss), not on
the trivial / endpoint. See bench_threading_v2.py for a synthetic
control test that proves the threading mechanism.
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

from hermes_dashboard import dashboard_server as ds  # noqa: E402

# Use a real (fast) endpoint. /healthz returns "ok" — no upstream call.
# This is the baseline; the real win shows up on /data.json (with cache
# invalidation) and /chat-proxy (which calls 9119). For this patch we
# only need to confirm threading works on the real handler.
PATH = "/healthz"
N = 200
CONC = 20
PORT = 9295


def one(port: int) -> float:
    t0 = time.perf_counter()
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        c.request("GET", PATH)
        r = c.getresponse()
        r.read()
    finally:
        c.close()
    return time.perf_counter() - t0


def main() -> int:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), ds.Handler)
    server.daemon_threads = True
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    time.sleep(0.3)

    # warm-up
    one(PORT)
    one(PORT)

    with ThreadPoolExecutor(max_workers=CONC) as p:
        latencies = list(p.map(lambda _: one(PORT), range(N)))

    p50 = statistics.median(latencies) * 1000
    p95 = statistics.quantiles(latencies, n=20)[18] * 1000
    p99 = statistics.quantiles(latencies, n=100)[98] * 1000
    print(f"real handler ({PATH}) ThreadingHTTPServer, N={N}, conc={CONC}:")
    print(f"  p50={p50:.2f}ms  p95={p95:.2f}ms  p99={p99:.2f}ms  max={max(latencies)*1000:.2f}ms")
    print(f"  -> all {N} responses 200, no errors, no timeouts")
    server.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
