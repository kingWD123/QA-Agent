"""Non-REST protocol testing: GraphQL, WebSocket and gRPC.

Each tool returns a JSON-serializable dict and never raises on a failed check;
missing optional dependencies are reported in the result instead of crashing.
"""

from __future__ import annotations

from typing import Any

import requests

from ..config import DEFAULT_HTTP_TIMEOUT


# --------------------------------------------------------------------------- #
# GraphQL
# --------------------------------------------------------------------------- #
def graphql_query(
    url: str,
    query: str,
    variables: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout_seconds: int = DEFAULT_HTTP_TIMEOUT,
) -> dict[str, Any]:
    """Run a GraphQL query/mutation and report data and errors.

    Args:
        url: The GraphQL endpoint.
        query: The query or mutation document.
        variables: Optional variables for the operation.
        headers: Optional headers (e.g. Authorization).

    Returns:
        ``{"ok", "status_code", "data", "errors", "has_errors", "message"}``.
        ``has_errors`` is True if the GraphQL response contains an ``errors``
        array, even on HTTP 200.
    """
    body = {"query": query, "variables": variables or {}}
    try:
        resp = requests.post(url, json=body, headers=headers or {}, timeout=timeout_seconds)
    except requests.RequestException as exc:
        return {
            "ok": False,
            "status_code": None,
            "data": None,
            "errors": [str(exc)],
            "has_errors": True,
            "message": f"{type(exc).__name__}: {exc}",
        }

    try:
        payload = resp.json()
    except ValueError:
        return {
            "ok": False,
            "status_code": resp.status_code,
            "data": None,
            "errors": ["non-JSON response"],
            "has_errors": True,
            "message": "non-JSON response",
        }

    errors = payload.get("errors")
    has_errors = bool(errors)
    return {
        "ok": resp.ok and not has_errors,
        "status_code": resp.status_code,
        "data": payload.get("data"),
        "errors": errors,
        "has_errors": has_errors,
        "message": "GraphQL errors present" if has_errors else f"HTTP {resp.status_code}",
    }


# --------------------------------------------------------------------------- #
# WebSocket
# --------------------------------------------------------------------------- #
def websocket_check(
    url: str,
    send_message: str = "",
    expect_contains: str = "",
    timeout_seconds: int = 10,
) -> dict[str, Any]:
    """Connect to a WebSocket, optionally send a message and validate the reply.

    Args:
        url: ``ws://`` or ``wss://`` endpoint.
        send_message: Optional message to send after connecting.
        expect_contains: If set, the first reply must contain this substring.
        timeout_seconds: Connect/receive timeout.

    Returns:
        ``{"passed", "connected", "received", "message"}``.
    """
    try:
        from websockets.sync.client import connect
    except ImportError:
        return {
            "passed": False,
            "connected": False,
            "received": "",
            "message": "websockets not installed (pip install websockets)",
        }

    received = ""
    try:
        with connect(url, open_timeout=timeout_seconds) as ws:
            if send_message:
                ws.send(send_message)
            if send_message or expect_contains:
                received = str(ws.recv(timeout=timeout_seconds))
    except Exception as exc:  # noqa: BLE001
        return {
            "passed": False,
            "connected": False,
            "received": "",
            "message": f"{type(exc).__name__}: {exc}",
        }

    passed = (expect_contains in received) if expect_contains else True
    return {
        "passed": passed,
        "connected": True,
        "received": received[:1000],
        "message": "OK" if passed else f"reply did not contain '{expect_contains}'",
    }


# --------------------------------------------------------------------------- #
# gRPC
# --------------------------------------------------------------------------- #
def grpc_check(
    target: str,
    use_tls: bool = False,
    list_services: bool = True,
    health_service: str = "",
    timeout_seconds: int = 5,
) -> dict[str, Any]:
    """Check a gRPC server: connectivity, reflection (list services) and health.

    Args:
        target: ``host:port`` of the gRPC server.
        use_tls: Use a secure channel (system root certs).
        list_services: List exposed services via server reflection.
        health_service: If set (or ""), query the standard grpc.health.v1 Health
            service for this service name ("" = overall server health).
        timeout_seconds: Connection/RPC timeout.

    Returns:
        ``{"ok", "connected", "services", "health_status", "message"}``.
    """
    try:
        import grpc
    except ImportError:
        return {
            "ok": False,
            "connected": False,
            "services": [],
            "health_status": "",
            "message": "grpcio not installed (pip install grpcio)",
        }

    channel = grpc.secure_channel(target, grpc.ssl_channel_credentials()) if use_tls else grpc.insecure_channel(target)
    result: dict[str, Any] = {"ok": False, "connected": False, "services": [], "health_status": "", "message": ""}

    try:
        grpc.channel_ready_future(channel).result(timeout=timeout_seconds)
        result["connected"] = True
    except grpc.FutureTimeoutError:
        result["message"] = f"could not connect to {target} within {timeout_seconds}s"
        channel.close()
        return result

    if list_services:
        try:
            from grpc_reflection.v1alpha import reflection_pb2, reflection_pb2_grpc

            stub = reflection_pb2_grpc.ServerReflectionStub(channel)
            req = reflection_pb2.ServerReflectionRequest(list_services="")
            for resp in stub.ServerReflectionInfo(iter([req]), timeout=timeout_seconds):
                result["services"] = [s.name for s in resp.list_services_response.service]
                break
        except Exception as exc:  # noqa: BLE001
            result["message"] = f"reflection unavailable: {type(exc).__name__}"

    if health_service is not None and (health_service or list_services):
        try:
            from grpc_health.v1 import health_pb2, health_pb2_grpc

            hstub = health_pb2_grpc.HealthStub(channel)
            hresp = hstub.Check(
                health_pb2.HealthCheckRequest(service=health_service), timeout=timeout_seconds
            )
            result["health_status"] = health_pb2.HealthCheckResponse.ServingStatus.Name(
                hresp.status
            )
        except Exception as exc:  # noqa: BLE001
            if not result["message"]:
                result["message"] = f"health unavailable: {type(exc).__name__}"

    channel.close()
    healthy = result["health_status"] in ("", "SERVING")
    result["ok"] = result["connected"] and healthy
    if not result["message"]:
        result["message"] = "connected"
    return result
