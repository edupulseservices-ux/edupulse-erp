"""Reproducible local baseline benchmark for EduPulse ERP.

Uses Flask's in-process test client, so results measure application rendering and
routing without network, reverse-proxy, TLS, or production database latency.
"""

from __future__ import annotations

import json
import math
import statistics
import time
from pathlib import Path

from app import app


RUNS = 500
WARMUP = 25
ENDPOINTS = ("/", "/login", "/does-not-exist")


def percentile(values: list[float], pct: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, math.ceil((pct / 100) * len(ordered)) - 1)
    return ordered[index]


def benchmark(path: str) -> dict[str, float | int | str]:
    client = app.test_client()
    for _ in range(WARMUP):
        client.get(path)

    timings: list[float] = []
    statuses: dict[int, int] = {}
    sizes: list[int] = []
    started = time.perf_counter()
    for _ in range(RUNS):
        request_started = time.perf_counter()
        response = client.get(path)
        timings.append((time.perf_counter() - request_started) * 1000)
        statuses[response.status_code] = statuses.get(response.status_code, 0) + 1
        sizes.append(len(response.data))
    elapsed = time.perf_counter() - started

    return {
        "path": path,
        "runs": RUNS,
        "status_counts": statuses,
        "errors": sum(count for status, count in statuses.items() if status >= 500),
        "response_bytes": round(statistics.mean(sizes)),
        "mean_ms": round(statistics.mean(timings), 3),
        "median_ms": round(statistics.median(timings), 3),
        "p95_ms": round(percentile(timings, 95), 3),
        "p99_ms": round(percentile(timings, 99), 3),
        "min_ms": round(min(timings), 3),
        "max_ms": round(max(timings), 3),
        "throughput_rps": round(RUNS / elapsed, 1),
    }


def main() -> None:
    output = {
        "method": "Flask in-process test client; sequential requests; warmed templates",
        "limitations": "Excludes network, TLS, reverse proxy, concurrency and production DB latency",
        "python": __import__("sys").version.split()[0],
        "route_count": len(list(app.url_map.iter_rules())),
        "results": [benchmark(path) for path in ENDPOINTS],
    }
    destination = Path("performance-results.json")
    destination.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
