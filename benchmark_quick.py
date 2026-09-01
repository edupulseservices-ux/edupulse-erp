"""Short in-process endpoint benchmark; see benchmark_perf.py for methodology."""
import json
import math
import statistics
import time
from pathlib import Path
from app import app

RUNS = 20

def pctl(xs, p):
    ys = sorted(xs)
    return ys[min(len(ys) - 1, math.ceil(p / 100 * len(ys)) - 1)]

def measure(path):
    client = app.test_client()
    client.get(path)
    times, statuses, sizes = [], {}, []
    start = time.perf_counter()
    for _ in range(RUNS):
        tick = time.perf_counter()
        response = client.get(path)
        times.append((time.perf_counter() - tick) * 1000)
        statuses[response.status_code] = statuses.get(response.status_code, 0) + 1
        sizes.append(len(response.data))
    elapsed = time.perf_counter() - start
    return {"path": path, "runs": RUNS, "status_counts": statuses,
            "errors": sum(v for k, v in statuses.items() if k >= 500),
            "response_bytes": round(statistics.mean(sizes)),
            "mean_ms": round(statistics.mean(times), 2),
            "median_ms": round(statistics.median(times), 2),
            "p95_ms": round(pctl(times, 95), 2), "p99_ms": round(pctl(times, 99), 2),
            "min_ms": round(min(times), 2), "max_ms": round(max(times), 2),
            "throughput_rps": round(RUNS / elapsed, 2)}

data = {"method": "Flask in-process test client; sequential; one warm-up request",
        "limitations": "Excludes network/TLS/proxy/concurrency and production DB latency",
        "route_count": len(list(app.url_map.iter_rules())),
        "results": [measure(p) for p in ("/", "/login", "/does-not-exist")]}
Path("performance-results.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
print(json.dumps(data, indent=2))
