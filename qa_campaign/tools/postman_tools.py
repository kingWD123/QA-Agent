"""Import Postman collections (v2.1) into the agent's suite format.

A Postman collection becomes a list of ``api`` cases that the deterministic
runner and the orchestrator can execute. Variables from the collection and an
optional environment export are resolved; unresolved ``{{var}}`` placeholders are
converted to the runner's ``{var}`` form so they can be filled from captured
state.

Best-effort assertion extraction from Postman test scripts:
- ``pm.response.to.have.status(200)`` / ``pm.response.code`` checks -> expected status
- ``responseTime ... to.be.below(N)``                              -> max_latency_ms
- ``to.include("X")`` / ``to.contain("X")``                        -> body_contains
Requests without recognizable assertions still run and pass on any 2xx response.
"""

from __future__ import annotations

import json
import pathlib
import re
from typing import Any

_VAR = re.compile(r"\{\{\s*([\w.-]+)\s*\}\}")
_RE_STATUS = re.compile(r"(?:have\.status\(|\.code\)\s*\.to\.(?:eql|equal|be\.eql|be\.equal)\()\s*(\d{3})")
_RE_STATUS2 = re.compile(r"response\.code\s*===?\s*(\d{3})")
_RE_LATENCY = re.compile(r"responseTime\)\s*\.to\.be\.below\(\s*(\d+)")
_RE_INCLUDE = re.compile(r"\.to\.(?:include|contain)\(\s*['\"]([^'\"]+)['\"]")


def _resolve(text: str, variables: dict[str, str]) -> str:
    """Replace {{var}} with a known value, else convert to the runner's {var}."""
    def repl(m: re.Match) -> str:
        key = m.group(1)
        return str(variables[key]) if key in variables else "{" + key + "}"

    return _VAR.sub(repl, text)


def _resolve_obj(obj: Any, variables: dict[str, str]) -> Any:
    if isinstance(obj, str):
        return _resolve(obj, variables)
    if isinstance(obj, dict):
        return {k: _resolve_obj(v, variables) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_resolve_obj(v, variables) for v in obj]
    return obj


def _env_variables(env: dict[str, Any]) -> dict[str, str]:
    values = env.get("values") or env.get("environment", {}).get("values", [])
    return {
        v["key"]: v.get("value", "")
        for v in values
        if isinstance(v, dict) and v.get("key") and v.get("enabled", True)
    }


def _headers(req: dict[str, Any]) -> dict[str, str]:
    out: dict[str, str] = {}
    for h in req.get("header", []) or []:
        if isinstance(h, dict) and h.get("key") and not h.get("disabled"):
            out[h["key"]] = h.get("value", "")
    return out


def _url(req: dict[str, Any]) -> str:
    url = req.get("url")
    if isinstance(url, dict):
        if url.get("raw"):
            return url["raw"]
        host = url.get("host", [])
        host_str = ".".join(host) if isinstance(host, list) else str(host)
        path = "/".join(url.get("path", []) or [])
        return f"{host_str}/{path}"
    return url or ""


def _body(req: dict[str, Any]) -> dict[str, Any] | None:
    body = req.get("body") or {}
    if body.get("mode") == "raw" and body.get("raw"):
        try:
            return json.loads(body["raw"])
        except (ValueError, TypeError):
            return None  # non-JSON raw bodies are not supported by http_request
    return None


def _expect_from_scripts(item: dict[str, Any]) -> dict[str, Any]:
    exec_lines: list[str] = []
    for event in item.get("event", []) or []:
        if event.get("listen") == "test":
            script = event.get("script", {})
            exec_lines += script.get("exec", []) or []
    text = "\n".join(exec_lines)

    expect: dict[str, Any] = {}
    m = _RE_STATUS.search(text) or _RE_STATUS2.search(text)
    if m:
        expect["status"] = int(m.group(1))
    m = _RE_LATENCY.search(text)
    if m:
        expect["max_latency_ms"] = int(m.group(1))
    m = _RE_INCLUDE.search(text)
    if m:
        expect["body_contains"] = m.group(1)
    return expect


def _walk(items: list[dict[str, Any]], variables: dict[str, str], cases: list[dict[str, Any]]) -> None:
    for item in items:
        if "item" in item:  # folder
            _walk(item["item"], variables, cases)
            continue
        req = item.get("request")
        if not req:
            continue
        if isinstance(req, str):  # shorthand "GET url"
            parts = req.split(" ", 1)
            req = {"method": parts[0], "url": parts[1] if len(parts) > 1 else ""}

        case: dict[str, Any] = {
            "id": item.get("name", f"case_{len(cases)+1}"),
            "type": "api",
            "description": item.get("name", ""),
            "request": _resolve_obj(
                {
                    "method": req.get("method", "GET"),
                    "url": _url(req),
                    "headers": _headers(req),
                    "json_body": _body(req),
                },
                variables,
            ),
        }
        # drop empty json_body so the runner sends none
        if case["request"].get("json_body") is None:
            case["request"].pop("json_body", None)

        expect = _expect_from_scripts(item)
        if expect:
            case["expect"] = expect
        cases.append(case)


def parse_postman_collection(
    collection: dict[str, Any], variables: dict[str, str] | None = None
) -> dict[str, Any]:
    """Convert a parsed Postman collection dict into a suite dict."""
    merged: dict[str, str] = {}
    for v in collection.get("variable", []) or []:
        if isinstance(v, dict) and v.get("key"):
            merged[v["key"]] = v.get("value", "")
    if variables:
        merged.update(variables)

    cases: list[dict[str, Any]] = []
    _walk(collection.get("item", []) or [], merged, cases)
    return {"name": collection.get("info", {}).get("name", "Postman collection"), "cases": cases}


def is_postman_collection(data: dict[str, Any]) -> bool:
    """Heuristic: does this parsed JSON look like a Postman v2 collection?"""
    info = data.get("info", {})
    schema = str(info.get("schema", ""))
    return "item" in data and ("postman" in schema or "_postman_id" in info or "name" in info)


def load_postman_collection(path: str, environment_path: str = "") -> dict[str, Any]:
    """Load a Postman collection file (+ optional environment) as a suite.

    Args:
        path: Path to a Postman v2.1 collection JSON export.
        environment_path: Optional Postman environment export JSON whose values
            are used to resolve ``{{variables}}``.

    Returns:
        ``{"ok": bool, "suite": dict, "case_count": int, "message": str}``.
        The orchestrator should iterate ``suite["cases"]`` (all of type ``api``)
        and delegate each to ``api_tester_agent``; the deterministic runner can
        run the file directly via ``load_test_suite``.
    """
    file_path = pathlib.Path(path)
    if not file_path.exists():
        return {"ok": False, "suite": {}, "case_count": 0, "message": f"No such file: {path}"}
    try:
        collection = json.loads(file_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        return {"ok": False, "suite": {}, "case_count": 0, "message": f"Invalid JSON: {exc}"}

    env_vars: dict[str, str] = {}
    if environment_path:
        env_file = pathlib.Path(environment_path)
        if env_file.exists():
            try:
                env_vars = _env_variables(json.loads(env_file.read_text(encoding="utf-8")))
            except ValueError:
                pass

    suite = parse_postman_collection(collection, env_vars)
    return {
        "ok": True,
        "suite": suite,
        "case_count": len(suite["cases"]),
        "message": f"Imported '{suite['name']}' with {len(suite['cases'])} request(s)",
    }
