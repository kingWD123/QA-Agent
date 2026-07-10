"""Webhook / callback verification tools for the callback_verifier sub-agent.

A lightweight HTTP server runs in a background thread and records every request
it receives. The QA agent can start the listener, trigger an action that should
fire a callback, then wait for and inspect the recorded callbacks.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

from ..config import DEFAULT_CALLBACK_PORT

# Module-level registry of received callbacks and the running server.
_received: list[dict[str, Any]] = []
_server: HTTPServer | None = None
_thread: threading.Thread | None = None
_lock = threading.Lock()


class _CallbackHandler(BaseHTTPRequestHandler):
    def _record(self, method: str) -> None:
        length = int(self.headers.get("Content-Length", 0) or 0)
        raw = self.rfile.read(length).decode("utf-8", "replace") if length else ""
        try:
            body: Any = json.loads(raw) if raw else None
        except ValueError:
            body = raw
        with _lock:
            _received.append(
                {
                    "method": method,
                    "path": self.path,
                    "headers": dict(self.headers),
                    "body": body,
                    "raw": raw,  # raw text, needed for HMAC signature checks
                    "received_at": time.time(),
                }
            )
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"status":"received"}')

    def do_GET(self) -> None:  # noqa: N802
        self._record("GET")

    def do_POST(self) -> None:  # noqa: N802
        self._record("POST")

    def do_PUT(self) -> None:  # noqa: N802
        self._record("PUT")

    def log_message(self, *args) -> None:  # silence default stderr logging
        pass


def start_listener(port: int = DEFAULT_CALLBACK_PORT) -> dict[str, Any]:
    """Start a background HTTP server that records incoming callbacks.

    Args:
        port: Local port to listen on. Pass ``0`` to let the OS pick a free
            port automatically (recommended to avoid conflicts). The actual
            port is returned in the callback URL. Any request path is accepted.

    Returns:
        ``{"ok": bool, "callback_url": str, "port": int, "message": str}``.
    """
    global _server, _thread
    if _server is not None:
        actual = _server.server_address[1]
        return {
            "ok": True,
            "callback_url": f"http://localhost:{actual}/",
            "port": actual,
            "message": "Listener already running",
        }
    with _lock:
        _received.clear()
    try:
        _server = HTTPServer(("0.0.0.0", port), _CallbackHandler)
    except OSError as exc:
        return {
            "ok": False,
            "callback_url": "",
            "port": 0,
            "message": f"Cannot bind port {port}: {exc}",
        }
    actual = _server.server_address[1]
    _thread = threading.Thread(target=_server.serve_forever, daemon=True)
    _thread.start()
    return {
        "ok": True,
        "callback_url": f"http://localhost:{actual}/",
        "port": actual,
        "message": f"Listening on port {actual}",
    }


def wait_for_callback(timeout_seconds: int = 30) -> dict[str, Any]:
    """Block until at least one callback is received or the timeout elapses.

    Args:
        timeout_seconds: Maximum time to wait for a callback.

    Returns:
        ``{"received": bool, "count": int, "callback": dict | None}`` where
        ``callback`` is the most recent recorded request.
    """
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        with _lock:
            if _received:
                return {
                    "received": True,
                    "count": len(_received),
                    "callback": _received[-1],
                }
        time.sleep(0.25)
    return {"received": False, "count": 0, "callback": None}


def get_callbacks() -> dict[str, Any]:
    """Return every callback recorded since the listener started.

    Returns:
        ``{"count": int, "callbacks": list}``.
    """
    with _lock:
        return {"count": len(_received), "callbacks": list(_received)}


def stop_listener() -> dict[str, Any]:
    """Stop the background callback listener and free the port.

    Returns:
        ``{"ok": bool, "message": str}``.
    """
    global _server, _thread
    if _server is None:
        return {"ok": True, "message": "No listener running"}
    _server.shutdown()
    _server.server_close()
    _server = None
    _thread = None
    return {"ok": True, "message": "Listener stopped"}


def _subset_match(expected: Any, actual: Any) -> bool:
    """True if every key/value in ``expected`` is present in ``actual`` (deep)."""
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return False
        return all(k in actual and _subset_match(v, actual[k]) for k, v in expected.items())
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(expected) > len(actual):
            return False
        return all(_subset_match(e, a) for e, a in zip(expected, actual))
    return expected == actual


def assert_callback_payload(
    callback: dict[str, Any], expected_subset: dict[str, Any]
) -> dict[str, Any]:
    """Assert that a received callback body contains the expected fields.

    Performs a deep *subset* match, so the callback may include extra fields.

    Args:
        callback: A recorded callback (from ``wait_for_callback`` /
            ``get_callbacks``); its ``body`` is checked.
        expected_subset: The minimal set of key/values the body must contain.

    Returns:
        ``{"passed": bool, "message": str}``.
    """
    body = callback.get("body")
    passed = _subset_match(expected_subset, body)
    return {
        "passed": passed,
        "message": "Payload matches expected subset"
        if passed
        else f"Payload mismatch. Expected subset {expected_subset}, got {body}",
    }


def verify_hmac_signature(
    raw_body: str,
    signature: str,
    secret: str,
    algorithm: str = "sha256",
) -> dict[str, Any]:
    """Verify an HMAC webhook signature (Stripe / GitHub style).

    Computes ``HMAC(secret, raw_body)`` and compares it to the provided
    signature using a constant-time comparison. A leading ``"<algo>="`` prefix
    (e.g. GitHub's ``sha256=...``) is tolerated.

    Args:
        raw_body: The raw request body exactly as received (callback["raw"]).
        signature: The signature sent by the provider (header value).
        secret: The shared signing secret.
        algorithm: Hash algorithm name, e.g. "sha256" or "sha1".

    Returns:
        ``{"passed": bool, "expected": str, "message": str}``.
    """
    try:
        digestmod = getattr(hashlib, algorithm)
    except AttributeError:
        return {"passed": False, "expected": "", "message": f"Unknown algorithm '{algorithm}'"}

    expected = hmac.new(secret.encode(), raw_body.encode(), digestmod).hexdigest()
    provided = signature.split("=", 1)[1] if "=" in signature else signature
    passed = hmac.compare_digest(expected, provided.strip())
    return {
        "passed": passed,
        "expected": expected,
        "message": "Signature valid" if passed else "Signature mismatch",
    }
