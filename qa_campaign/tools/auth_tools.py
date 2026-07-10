"""Authentication helpers for API testing.

Covers the common flows so a job can obtain a token and reuse it across the
requests of its test case.
"""

from __future__ import annotations

import base64
from typing import Any

import requests

from ..config import DEFAULT_HTTP_TIMEOUT
from .api_tools import extract_json_path


def basic_auth_header(username: str, password: str) -> dict[str, Any]:
    """Build an HTTP Basic Authorization header value.

    Returns:
        ``{"header": "Basic <base64>", "value": "<base64>"}``.
    """
    token = base64.b64encode(f"{username}:{password}".encode()).decode()
    return {"header": f"Basic {token}", "value": token}


def bearer_header(token: str) -> dict[str, Any]:
    """Build a Bearer Authorization header value from a raw token.

    Returns:
        ``{"header": "Bearer <token>"}``.
    """
    return {"header": f"Bearer {token}"}


def oauth2_client_credentials(
    token_url: str,
    client_id: str,
    client_secret: str,
    scope: str = "",
    timeout_seconds: int = DEFAULT_HTTP_TIMEOUT,
) -> dict[str, Any]:
    """Fetch an access token using the OAuth2 client-credentials grant.

    Args:
        token_url: The token endpoint.
        client_id: OAuth2 client id.
        client_secret: OAuth2 client secret.
        scope: Optional space-separated scopes.

    Returns:
        ``{"ok": bool, "access_token": str, "token_type": str,
        "expires_in": int, "authorization": "Bearer ...", "message": str}``.
    """
    data = {"grant_type": "client_credentials"}
    if scope:
        data["scope"] = scope
    return _token_request(
        token_url, data, timeout_seconds, auth=(client_id, client_secret)
    )


def oauth2_password(
    token_url: str,
    username: str,
    password: str,
    client_id: str = "",
    client_secret: str = "",
    scope: str = "",
    timeout_seconds: int = DEFAULT_HTTP_TIMEOUT,
) -> dict[str, Any]:
    """Fetch an access token using the OAuth2 resource-owner password grant.

    Returns:
        Same shape as ``oauth2_client_credentials``.
    """
    data = {"grant_type": "password", "username": username, "password": password}
    if client_id:
        data["client_id"] = client_id
    if client_secret:
        data["client_secret"] = client_secret
    if scope:
        data["scope"] = scope
    return _token_request(token_url, data, timeout_seconds, auth=None)


def api_login(
    url: str,
    credentials: dict[str, Any],
    token_path: str = "token",
    timeout_seconds: int = DEFAULT_HTTP_TIMEOUT,
) -> dict[str, Any]:
    """Log in to a custom JSON login endpoint and extract the token.

    POSTs ``credentials`` as JSON and reads the token from the response using a
    dotted ``token_path`` (e.g. "data.access_token").

    Returns:
        ``{"ok": bool, "access_token": str, "authorization": "Bearer ...",
        "message": str}``.
    """
    try:
        resp = requests.post(url, json=credentials, timeout=timeout_seconds)
    except requests.RequestException as exc:
        return {"ok": False, "access_token": "", "authorization": "", "message": str(exc)}

    try:
        payload = resp.json()
    except ValueError:
        return {"ok": False, "access_token": "", "authorization": "", "message": "non-JSON response"}

    found = extract_json_path(payload, token_path)
    if not found["found"]:
        return {
            "ok": False,
            "access_token": "",
            "authorization": "",
            "message": f"token not found at '{token_path}'",
        }
    token = str(found["value"])
    return {
        "ok": resp.ok,
        "access_token": token,
        "authorization": f"Bearer {token}",
        "message": f"HTTP {resp.status_code}",
    }


def _token_request(
    token_url: str,
    data: dict[str, Any],
    timeout_seconds: int,
    auth: tuple[str, str] | None,
) -> dict[str, Any]:
    try:
        resp = requests.post(token_url, data=data, auth=auth, timeout=timeout_seconds)
    except requests.RequestException as exc:
        return {"ok": False, "access_token": "", "message": str(exc)}

    try:
        payload = resp.json()
    except ValueError:
        return {"ok": False, "access_token": "", "message": f"non-JSON token response ({resp.status_code})"}

    token = payload.get("access_token", "")
    return {
        "ok": bool(token) and resp.ok,
        "access_token": token,
        "token_type": payload.get("token_type", ""),
        "expires_in": payload.get("expires_in", 0),
        "authorization": f"Bearer {token}" if token else "",
        "message": payload.get("error_description") or f"HTTP {resp.status_code}",
    }
