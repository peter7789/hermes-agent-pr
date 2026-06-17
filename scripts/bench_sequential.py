"""
Sequential-latency benchmark: single client, fast loop, measures the
**server-side handling time** per request directly. This avoids the
Windows ThreadPoolExecutor client bottleneck by doing one request at
a time on a single connection.

This is the cleanest apples-to-apples test for whether
`ThreadingHTTPServer` adds request-handling overhead vs
`HTTPServer` on the real dashboard_server handler.

For requests that take <1ms server-side, both should be identical.
The win shows up at the p99 end under concurrent load (see
bench_threading_v2.py for the latency reduction story).
"""
from __future__ import annotations

import http.client
import http.server
import statistics
import sys
import threading
import time
from pathlib import Path

REPO = Path(r"D:\hermes-stack\repo\hermes-dashboard\src")
sys.path.insert(0, str(REPO))

from hermes_dashboard import dashboard_server as ds  # noqa: E402

PATH = "/healthz"
N = 100
PORT_THREADED = 9296
PORT_SERIAL = 9297


def one(port: int) -> float:
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    t0 = time.perf_counter()
    c.request("GET", PATH)
    r = c.getresponse()
    r.read()
    c.close()
    return time.perf_counter() - t0


def run(server_cls, port: int) -> list:
    server = server_cls(("127.0.0.1", port), ds.Handler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    time.sleep(0.3)
    # warm-up
    one(port); one(port)
    try:
        lat = [one(port) for _ in range(N)]
        return lat
    finally:
        server.shutdown()
        server.server_close()


def main() -> int:
    print(f"=== sequential latency ({PATH}), N={N}, single client ===\n")

    serial = run(http.server.HTTPServer, PORT_SERIAL)
    print(f"HTTPServer (serial)          "
          f"p50={statistics.median(serial)*1000:6.2f}ms  "
          f"p99={statistics.quantiles(serial, n=100)[98]*1000:6.2f}ms  "
          f"max={max(serial)*1000:6.2f}ms")

    threaded = run(http.server.ThreadingHTTPServer, PORT_THREADED)
    print(f"ThreadingHTTPServer          "
          f"p50={statistics.median(threaded)*1000:6.2f}ms  "
          f"p99={statistics.quantiles(threaded, n=100)[98]*1000:6.2f}ms  "
          f"max={max(threaded)*1000:6.2f}ms")

    overhead_p50 = (statistics.median(threaded) - statistics.median(serial)) * 1000
    print(f"\nthreading overhead at p50: {overhead_p50:+.2f}ms (expect ~0 to +1ms)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
