from __future__ import annotations

import json
import logging
import pathlib
import re
import time
from typing import Any

logger = logging.getLogger("qa_agent.trace")
if not logger.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(asctime)s [qa.trace] %(message)s", "%H:%M:%S"))
    logger.addHandler(_h)
logger.setLevel(logging.INFO)

# In-memory trace (most recent run). Use get_trace()/reset_trace() to access.
_TRACE: list[dict[str, Any]] = []

# Screenshots captured during the current run (label + path), harvested
# automatically whenever a screenshot tool runs. The report embeds these.
_SCREENSHOTS: list[dict[str, str]] = []
_SHOT_PATH_RE = re.compile(r"\]\(([^)]+\.png)\)")


def record_screenshot(path: str, label: str = "") -> None:
    """Register a captured screenshot so the report can embed it."""
    path = (path or "").strip().strip('"')
    if not path:
        return
    if any(s["path"] == path for s in _SCREENSHOTS):
        return
    _SCREENSHOTS.append({"label": label or pathlib.Path(path).stem, "path": path})


def get_screenshots() -> list[dict[str, str]]:
    """Return the screenshots captured during the current run."""
    return list(_SCREENSHOTS)


def reset_screenshots() -> None:
    """Clear the screenshot registry (called at the start of each turn)."""
    _SCREENSHOTS.clear()


def _harvest_screenshot(args: dict[str, Any], tool_response: Any) -> None:
    path = ""
    if isinstance(args, dict):
        path = args.get("filename") or args.get("path") or ""
    if not path:
        m = _SHOT_PATH_RE.search(str(tool_response))
        if m:
            path = m.group(1)
    if path:
        record_screenshot(path)

_SENSITIVE = (
    "authorization",
    "secret",
    "client_secret",
    "password",
    "token",
    "api_key",
    "apikey",
    "x-api-key",
    "signature",
)


def _redact(obj: Any) -> Any:
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if any(s in str(k).lower() for s in _SENSITIVE):
                out[k] = "***"
            else:
                out[k] = _redact(v)
        return out
    if isinstance(obj, list):
        return [_redact(v) for v in obj]
    return obj


def _short(obj: Any, limit: int = 300) -> str:
    try:
        text = json.dumps(_redact(obj), default=str, ensure_ascii=False)
    except (TypeError, ValueError):
        text = str(obj)
    return text if len(text) <= limit else text[:limit] + "…"


def before_tool(tool: Any, args: dict[str, Any], tool_context: Any) -> None:
    """Log + record a tool invocation just before it runs."""
    entry = {
        "event": "tool_call",
        "tool": getattr(tool, "name", str(tool)),
        "args": _redact(args),
        "ts": time.time(),
    }
    _TRACE.append(entry)
    logger.info("→ %s %s", entry["tool"], _short(args))
    return None


def after_tool(
    tool: Any, args: dict[str, Any], tool_context: Any, tool_response: Any
) -> None:
    """Log + record a tool result just after it runs."""
    name = getattr(tool, "name", str(tool))
    if "screenshot" in name.lower():
        _harvest_screenshot(args, tool_response)
    verdict = ""
    if isinstance(tool_response, dict):
        if "passed" in tool_response:
            verdict = " PASS" if tool_response["passed"] else " FAIL"
        elif "ok" in tool_response:
            verdict = " ok" if tool_response["ok"] else " err"
    _TRACE.append(
        {
            "event": "tool_result",
            "tool": name,
            "response": _redact(tool_response),
            "ts": time.time(),
        }
    )
    logger.info("←%s %s %s", verdict, name, _short(tool_response))
    return None


def on_tool_error(
    tool: Any, args: dict[str, Any], tool_context: Any, error: Exception
) -> dict[str, Any]:
    """Convert a raised tool error into a result so the run CONTINUES.

    Without this, an exception from a tool (e.g. a transport error from an MCP
    server) would abort the whole agent run. Returning a dict makes it a normal
    (failed) tool result, so the agent can record the failure and move on to the
    next step instead of stopping.
    """
    name = getattr(tool, "name", str(tool))
    _TRACE.append(
        {"event": "tool_error", "tool": name, "error": f"{type(error).__name__}: {error}", "ts": time.time()}
    )
    logger.info("✗ %s ERROR %s", name, str(error)[:200])
    return {
        "ok": False,
        "passed": False,
        "error": f"{type(error).__name__}: {error}",
        "note": "Tool failed; treat this step as FAILED and continue with the remaining steps.",
    }


def before_agent(callback_context: Any) -> None:
    """Log when an agent turn begins and reset the per-run screenshot registry."""
    reset_screenshots()
    name = getattr(getattr(callback_context, "_invocation_context", None), "agent", None)
    logger.info("▶ agent start: %s", getattr(name, "name", "agent"))
    return None


def get_trace() -> list[dict[str, Any]]:
    """Return the recorded trace entries for the current process."""
    return list(_TRACE)


def reset_trace() -> None:
    """Clear the in-memory trace."""
    _TRACE.clear()
