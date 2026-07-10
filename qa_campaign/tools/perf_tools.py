"""Load / performance testing tools.

Fires many HTTP requests concurrently and reports latency percentiles,
throughput and error rate. Pure Python (threads + requests), no external load
tool required.
"""

from __future__ import annotations

import statistics
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

import requests

from ..config import DEFAULT_HTTP_TIMEOUT

_DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = max(0, min(len(ordered) - 1, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return round(ordered[k], 2)


def load_test(
    method: str,
    url: str,
    num_requests: int = 50,
    concurrency: int = 10,
    headers: dict[str, str] | None = None,
    json_body: dict[str, Any] | None = None,
    timeout_seconds: int = DEFAULT_HTTP_TIMEOUT,
    expected_status: int = 0,
    max_p95_ms: float = 0.0,
    max_error_rate: float = 0.0,
) -> dict[str, Any]:
    """Run a concurrent load test against one endpoint and report statistics.

    Args:
        method: HTTP verb.
        url: Target endpoint.
        num_requests: Total number of requests to send.
        concurrency: Number of requests in flight at once.
        headers: Optional request headers.
        json_body: Optional JSON body (POST/PUT/PATCH).
        timeout_seconds: Per-request timeout.
        expected_status: If > 0, responses with another status count as errors.
        max_p95_ms: If > 0, the run FAILS when p95 latency exceeds this SLA.
        max_error_rate: If > 0, the run FAILS when the error rate exceeds this
            fraction (e.g. 0.01 = 1%).

    Returns:
        Stats dict including ``passed``, ``requests``, ``errors``,
        ``error_rate``, ``rps`` (throughput) and latency
        ``min/avg/p50/p95/p99/max`` in ms.
    """
    latencies: list[float] = []
    statuses: list[int] = []
    errors = 0
    merged_headers = {"User-Agent": _DEFAULT_USER_AGENT, **(headers or {})}

    def _one() -> tuple[float, int | None]:
        start = time.perf_counter()
        try:
            resp = requests.request(
                method.upper(),
                url,
                headers=merged_headers,
                json=json_body,
                timeout=timeout_seconds,
            )
            return (time.perf_counter() - start) * 1000.0, resp.status_code
        except requests.RequestException:
            return (time.perf_counter() - start) * 1000.0, None

    wall_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max(1, concurrency)) as pool:
        futures = [pool.submit(_one) for _ in range(max(1, num_requests))]
        for fut in as_completed(futures):
            elapsed, status = fut.result()
            latencies.append(elapsed)
            if status is None:
                errors += 1
            else:
                statuses.append(status)
                if expected_status and status != expected_status:
                    errors += 1
    wall = time.perf_counter() - wall_start

    total = len(latencies)
    error_rate = round(errors / total, 4) if total else 1.0
    p95 = _percentile(latencies, 95)

    checks_passed = True
    reasons = []
    if max_p95_ms and p95 > max_p95_ms:
        checks_passed = False
        reasons.append(f"p95 {p95}ms > SLA {max_p95_ms}ms")
    if max_error_rate and error_rate > max_error_rate:
        checks_passed = False
        reasons.append(f"error rate {error_rate} > {max_error_rate}")

    return {
        "passed": checks_passed,
        "message": "; ".join(reasons) or "within SLA",
        "requests": total,
        "errors": errors,
        "error_rate": error_rate,
        "rps": round(total / wall, 2) if wall else 0.0,
        "duration_s": round(wall, 3),
        "status_counts": {s: statuses.count(s) for s in set(statuses)},
        "latency_ms": {
            "min": round(min(latencies), 2) if latencies else 0.0,
            "avg": round(statistics.mean(latencies), 2) if latencies else 0.0,
            "p50": _percentile(latencies, 50),
            "p95": p95,
            "p99": _percentile(latencies, 99),
            "max": round(max(latencies), 2) if latencies else 0.0,
        },
    }
