"""Load declarative test suites (YAML or JSON) for the orchestrator to run.

A suite lets users describe a whole QA campaign in a file instead of typing it
out. The orchestrator reads it and dispatches each case to the right sub-agent.

Example (see ``suites/smoke_suite.yaml``):

    name: Checkout smoke suite
    base_url: https://api.example.com
    cases:
      - id: health
        type: api
        request: { method: GET, path: /health }
        expect: { status: 200 }
"""

from __future__ import annotations

import json
import pathlib
from typing import Any


def load_test_suite(path: str) -> dict[str, Any]:
    """Read and parse a YAML or JSON test-suite file.

    Args:
        path: Path to a ``.yaml``/``.yml``/``.json`` suite file.

    Returns:
        ``{"ok": bool, "suite": dict, "case_count": int, "message": str}``.
        On success ``suite`` is the parsed structure; the orchestrator should
        then iterate ``suite["cases"]`` and delegate each to a sub-agent.
    """
    file_path = pathlib.Path(path)
    if not file_path.exists():
        return {"ok": False, "suite": {}, "case_count": 0, "message": f"No such file: {path}"}

    # Excel test sheets are converted to api cases.
    if file_path.suffix.lower() in (".xlsx", ".xlsm", ".xls"):
        from .excel_tools import excel_to_suite

        return excel_to_suite(path)

    text = file_path.read_text(encoding="utf-8")
    try:
        if file_path.suffix.lower() in (".yaml", ".yml"):
            import yaml

            suite = yaml.safe_load(text)
        else:
            suite = json.loads(text)
    except Exception as exc:  # noqa: BLE001 - report parse errors to the model
        return {"ok": False, "suite": {}, "case_count": 0, "message": f"Parse error: {exc}"}

    if not isinstance(suite, dict):
        return {"ok": False, "suite": {}, "case_count": 0, "message": "Suite root must be a mapping"}

    # Transparently accept Postman v2.1 collections.
    from .postman_tools import is_postman_collection, parse_postman_collection

    if is_postman_collection(suite):
        suite = parse_postman_collection(suite)

    cases = suite.get("cases", [])
    return {
        "ok": True,
        "suite": suite,
        "case_count": len(cases) if isinstance(cases, list) else 0,
        "message": f"Loaded suite '{suite.get('name', path)}' with {len(cases)} case(s)",
    }
