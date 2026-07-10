from __future__ import annotations

import os
import shutil

from google.adk.tools.mcp_tool import McpToolset, StdioConnectionParams
from mcp import StdioServerParameters


def _resolve(executable: str) -> str:
    """Return the absolute path of a launcher (npx/uvx).

    On Windows these are ``.CMD`` / ``.EXE`` shims that ``subprocess`` will not
    find from the bare name, so we resolve them explicitly for reliability.
    """
    return shutil.which(executable) or executable


def playwright_toolset(
    headless: bool = True,
    tool_filter: list[str] | None = None,
    timeout_seconds: float = 60.0,
    isolated: bool = False,
    output_dir: str | None = None,
) -> McpToolset:
    """Playwright MCP toolset for web/UI testing.

    Exposes browser tools such as ``browser_navigate``, ``browser_snapshot``,
    ``browser_click``, ``browser_type``, ``browser_evaluate``,
    ``browser_network_requests`` and ``browser_console_messages``.

    Args:
        headless: run the browser without a visible window.
        isolated: give this server its own in-memory browser profile. REQUIRED
            when several web jobs run at once — the default shared profile is
            locked to a single instance, so concurrent jobs would otherwise fail
            with "Browser is already in use ... use --isolated".
        output_dir: directory the server writes screenshots/files to. Point all
            web jobs at the reports' screenshots dir so the report can embed them.
    """
    args = ["-y", "@playwright/mcp@latest"]
    if headless:
        args.append("--headless")
    if isolated:
        args.append("--isolated")
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        args += ["--output-dir", os.path.abspath(output_dir)]
    return McpToolset(
        connection_params=StdioConnectionParams(
            server_params=StdioServerParameters(command=_resolve("npx"), args=args),
            timeout=timeout_seconds,
        ),
        tool_filter=tool_filter,
    )
