"""Build one isolated executor agent (a "job") per QA test case.

The planner fans the defined test cases out across parallel jobs. Each job is a
self-contained ``LlmAgent`` that runs a *single* test case end-to-end and writes
its structured result to a unique state key (``job_result_<index>``), so the jobs
never interfere with one another:

- a **web** job gets its own freshly-spawned Playwright MCP browser, so two web
  jobs running at once drive two separate, isolated browser sessions;
- an **api** job gets the stateless HTTP/auth/callback/protocol tools and keeps
  any intermediate values (tokens, ids) in its own context — it deliberately
  does NOT use the shared session-variable tools, which would leak across jobs.

Cross-test dependencies are handled WITHOUT breaking that isolation: the planner
runs jobs in dependency waves and, between waves, hands a downstream job the
concrete values an upstream job ``produced`` (its ``inputs``). A job that is
asked to ``produce`` values returns them in its result's ``outputs`` map.

Keeping the job-building logic here (separate from the planner orchestration in
``agent.py``) keeps each layer focused: ``agent.py`` decides *what* to run and in
*what order*, ``job.py`` decides *how* one case is turned into a runnable agent.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

from google.adk.agents import LlmAgent

from ...config import (
    PLAYWRIGHT_HEADLESS,
    RELIABLE_GEN_CONFIG,
    REPORTS_DIR,
    WORKER_MODEL,
)
from ...mcp_servers import playwright_toolset
from ...observability import after_tool, before_tool, on_tool_error
from ...tools import (
    api_login,
    assert_callback_payload,
    assert_header,
    assert_response,
    assert_status,
    basic_auth_header,
    bearer_header,
    extract_json_path,
    get_callbacks,
    graphql_query,
    grpc_check,
    http_request,
    load_test,
    oauth2_client_credentials,
    oauth2_password,
    start_listener,
    stop_listener,
    validate_json_schema,
    verify_hmac_signature,
    wait_for_callback,
    websocket_check,
)
from . import prompt

JOB_RESULT_PREFIX = "job_result_"

# Where web jobs drop their screenshots (the Playwright MCP --output-dir).
SCREENSHOTS_DIR = os.path.join(REPORTS_DIR, "screenshots")

# Stateless tools an api job needs.
_API_TOOLS = [
    http_request,
    assert_status,
    assert_header,
    assert_response,
    validate_json_schema,
    extract_json_path,
    api_login,
    oauth2_client_credentials,
    oauth2_password,
    bearer_header,
    basic_auth_header,
    start_listener,
    wait_for_callback,
    get_callbacks,
    assert_callback_payload,
    verify_hmac_signature,
    stop_listener,
    load_test,
    graphql_query,
    websocket_check,
    grpc_check,
]

def _dependency_block(case: dict[str, Any], inputs: dict[str, Any] | None) -> str:
    """Instruction snippet describing the values this case consumes / produces.

    ``inputs`` are concrete values an upstream test already produced; the job
    must use them verbatim (e.g. an auth token) instead of inventing them. The
    static wording lives in ``prompt.py``; here we only fill in the values.
    """
    lines: list[str] = []
    if inputs:
        lines.append(
            prompt.INPUTS_HEADER + json.dumps(inputs, ensure_ascii=False, indent=2)
        )
    produces = case.get("produces")
    if produces:
        names = produces if isinstance(produces, list) else [produces]
        lines.append(prompt.PRODUCES_LINE.format(names=", ".join(str(n) for n in names)))
    return "\n".join(lines)


def job_output_key(index: int) -> str:
    """State key a job writes its result to (unique per job for isolation)."""
    return f"{JOB_RESULT_PREFIX}{index}"


def _slug(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_")
    return slug[:40] or "case"


def build_job_agent(
    index: int, case: dict[str, Any], inputs: dict[str, Any] | None = None
) -> LlmAgent:
    """Create the isolated executor agent for a single test case.

    Args:
        index: Position of the case in the suite; used for unique names/keys.
        case: One test case dict produced by the dispatcher (id, type, category,
            and the execution details).
        inputs: Concrete values produced by upstream tests that this case
            ``consumes`` (resolved by the planner), injected so the job uses them
            verbatim instead of inventing them.

    Returns:
        An ``LlmAgent`` configured to run just this case and emit the standard
        job-result JSON under ``job_result_<index>``.
    """
    case_type = str(case.get("type") or "api").strip().lower()
    job_id = f"job_{index}_{_slug(case.get('id', index))}"
    case_json = json.dumps(case, ensure_ascii=False, indent=2)
    dependency_block = _dependency_block(case, inputs)

    if case_type == "web":
        # A fresh, ISOLATED toolset per job => its own in-memory browser profile,
        # so several web jobs can run at once without the "browser already in
        # use" lock. Screenshots go to the shared reports dir so the report can
        # embed them.
        instruction = prompt.WEB_INSTRUCTION.replace("{case}", case_json).replace(
            "{job_id}", job_id
        )
        tools = [
            playwright_toolset(
                headless=PLAYWRIGHT_HEADLESS,
                isolated=True,
                output_dir=SCREENSHOTS_DIR,
            )
        ]
    else:
        instruction = prompt.API_INSTRUCTION.replace("{case}", case_json)
        tools = _API_TOOLS

    if dependency_block:
        instruction += "\n" + dependency_block

    return LlmAgent(
        model=WORKER_MODEL,
        name=job_id[:60],
        description=f"Isolated executor for test case '{case.get('id', index)}'.",
        instruction=lambda _ctx, _text=instruction: _text,
        output_key=job_output_key(index),
        tools=tools,
        generate_content_config=RELIABLE_GEN_CONFIG,
        before_tool_callback=before_tool,
        after_tool_callback=after_tool,
        on_tool_error_callback=on_tool_error,
    )
