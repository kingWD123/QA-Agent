"""HTTP / REST API testing tools for the api_tester sub-agent.

Every function returns a JSON-serializable dict so the LLM can reason about the
result. Functions never raise on an assertion failure; they return a structured
``{"passed": bool, ...}`` payload instead.
"""

from __future__ import annotations

import time
from typing import Any

import requests

from ..config import DEFAULT_HTTP_TIMEOUT

# Many APIs / WAFs drop connections from the default "python-requests" UA.
_DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
_TRANSPORT_RETRIES = 2  # retries on connection-aborted / reset / timeout


def http_request(
    method: str,
    url: str,
    headers: dict[str, str] | None = None,
    params: dict[str, str] | None = None,
    json_body: dict[str, Any] | None = None,
    timeout_seconds: int = DEFAULT_HTTP_TIMEOUT,
) -> dict[str, Any]:
    """Send a single HTTP request and capture the full response.

    Args:
        method: HTTP verb, e.g. "GET", "POST", "PUT", "PATCH", "DELETE".
        url: Absolute URL of the endpoint under test.
        headers: Optional request headers (auth, content-type, ...).
        params: Optional URL query-string parameters.
        json_body: Optional JSON request body (for POST/PUT/PATCH).
        timeout_seconds: Abort the request after this many seconds.

    Returns:
        A dict with the request outcome: ``ok``, ``status_code``,
        ``elapsed_ms``, response ``headers``, parsed ``json`` body (or ``null``)
        and raw ``text`` (truncated). On a transport error, ``ok`` is False and
        ``error`` describes the failure.
    """
    # Send a browser-like User-Agent by default (caller headers win).
    merged_headers = {"User-Agent": _DEFAULT_USER_AGENT, **(headers or {})}

    start = time.perf_counter()
    response = None
    last_exc: Exception | None = None
    for attempt in range(_TRANSPORT_RETRIES + 1):
        try:
            response = requests.request(
                method=method.upper(),
                url=url,
                headers=merged_headers,
                params=params or {},
                json=json_body,
                timeout=timeout_seconds,
            )
            break
        except (requests.ConnectionError, requests.Timeout) as exc:
            # Transient transport errors: back off and retry.
            last_exc = exc
            if attempt < _TRANSPORT_RETRIES:
                time.sleep(0.5 * (attempt + 1))
                continue
        except requests.RequestException as exc:
            last_exc = exc
            break

    if response is None:
        return {
            "ok": False,
            "error": f"{type(last_exc).__name__}: {last_exc}",
            "retries": _TRANSPORT_RETRIES,
            "url": url,
            "method": method.upper(),
        }

    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    try:
        parsed = response.json()
    except ValueError:
        parsed = None

    return {
        "ok": True,
        "status_code": response.status_code,
        "elapsed_ms": elapsed_ms,
        "headers": dict(response.headers),
        "json": parsed,
        "text": response.text[:4000],
        "url": url,
        "method": method.upper(),
    }


def assert_status(actual_status: int, expected_status: int) -> dict[str, Any]:
    """Assert that an HTTP status code matches the expected value.

    Args:
        actual_status: The status code actually returned by the endpoint.
        expected_status: The status code the test expects.

    Returns:
        ``{"passed": bool, "message": str}``.
    """
    passed = actual_status == expected_status
    return {
        "passed": passed,
        "message": (
            f"Status OK ({actual_status})"
            if passed
            else f"Expected {expected_status}, got {actual_status}"
        ),
    }


def validate_json_schema(
    payload: dict[str, Any], schema: dict[str, Any]
) -> dict[str, Any]:
    """Validate a JSON payload against a JSON Schema.

    Args:
        payload: The JSON object returned by the API.
        schema: A JSON Schema (draft 7+) describing the expected structure.

    Returns:
        ``{"passed": bool, "message": str}``. When validation fails, the message
        contains the offending path and reason.
    """
    try:
        from jsonschema import Draft7Validator
    except ImportError:
        return {
            "passed": False,
            "message": "jsonschema is not installed (pip install jsonschema)",
        }

    validator = Draft7Validator(schema)
    errors = sorted(validator.iter_errors(payload), key=lambda e: list(e.path))
    if not errors:
        return {"passed": True, "message": "Payload matches schema"}

    details = "; ".join(
        f"{'/'.join(map(str, e.path)) or '<root>'}: {e.message}" for e in errors[:10]
    )
    return {"passed": False, "message": f"{len(errors)} schema error(s): {details}"}


def extract_json_path(payload: dict[str, Any], dotted_path: str) -> dict[str, Any]:
    """Read a value out of a JSON payload using a simple dotted path.

    Supports object keys and list indices, e.g. "data.items.0.id".

    Args:
        payload: The JSON object to read from.
        dotted_path: Dot-separated path to the desired value.

    Returns:
        ``{"found": bool, "value": Any, "message": str}``.
    """
    current: Any = payload
    for part in dotted_path.split("."):
        if isinstance(current, list):
            try:
                current = current[int(part)]
            except (ValueError, IndexError):
                return {"found": False, "value": None, "message": f"Bad index '{part}'"}
        elif isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return {
                "found": False,
                "value": None,
                "message": f"Path stops at '{part}'",
            }
    return {"found": True, "value": current, "message": "OK"}


def assert_header(
    headers: dict[str, str], name: str, expected_value: str = ""
) -> dict[str, Any]:
    """Assert that a response header is present (optionally with a given value).

    Header lookup is case-insensitive. If ``expected_value`` is non-empty the
    header value must contain it.

    Args:
        headers: The response headers (from ``http_request``).
        name: Header name to check, e.g. "Content-Type".
        expected_value: Optional substring the header value must contain.

    Returns:
        ``{"passed": bool, "message": str, "actual": str}``.
    """
    lower = {k.lower(): v for k, v in (headers or {}).items()}
    actual = lower.get(name.lower())
    if actual is None:
        return {"passed": False, "message": f"Header '{name}' missing", "actual": ""}
    if expected_value and expected_value not in actual:
        return {
            "passed": False,
            "message": f"Header '{name}' = '{actual}', expected to contain "
            f"'{expected_value}'",
            "actual": actual,
        }
    return {"passed": True, "message": f"Header '{name}' OK", "actual": actual}


def assert_response(
    response: dict[str, Any],
    expected_status: int = 0,
    max_latency_ms: float = 0.0,
    required_headers: list[str] | None = None,
    body_contains: str = "",
) -> dict[str, Any]:
    """Run several common API assertions against one response in a single call.

    Any argument left at its default/empty value is skipped.

    Args:
        response: The dict returned by ``http_request``.
        expected_status: If > 0, the status code must equal this.
        max_latency_ms: If > 0, ``elapsed_ms`` must be at or below this SLA.
        required_headers: Header names that must be present (case-insensitive).
        body_contains: Substring that must appear in the raw response text.

    Returns:
        ``{"passed": bool, "checks": [ {name, passed, message} ], "summary": str}``.
    """
    checks: list[dict[str, Any]] = []

    if not response.get("ok", False):
        checks.append(
            {
                "name": "transport",
                "passed": False,
                "message": response.get("error", "request failed"),
            }
        )

    if expected_status:
        actual = response.get("status_code")
        checks.append(
            {
                "name": "status",
                "passed": actual == expected_status,
                "message": f"expected {expected_status}, got {actual}",
            }
        )

    if max_latency_ms:
        actual_ms = response.get("elapsed_ms", float("inf"))
        checks.append(
            {
                "name": "latency",
                "passed": actual_ms <= max_latency_ms,
                "message": f"{actual_ms} ms (SLA {max_latency_ms} ms)",
            }
        )

    for header in required_headers or []:
        result = assert_header(response.get("headers", {}), header)
        checks.append({"name": f"header:{header}", **result})

    if body_contains:
        text = response.get("text", "") or ""
        checks.append(
            {
                "name": "body_contains",
                "passed": body_contains in text,
                "message": f"'{body_contains}' "
                + ("found" if body_contains in text else "NOT found"),
            }
        )

    passed = all(c["passed"] for c in checks) if checks else True
    n_pass = sum(1 for c in checks if c["passed"])
    return {
        "passed": passed,
        "checks": checks,
        "summary": f"{n_pass}/{len(checks)} checks passed",
    }
