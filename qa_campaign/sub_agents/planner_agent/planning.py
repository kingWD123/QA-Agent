from __future__ import annotations

import json
import re
from typing import Any

_JSON_ARRAY_RE = re.compile(r"\[.*\]", re.DOTALL)
_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def case_id(case: dict[str, Any], index: int) -> str:
    """Stable id for a case (falls back to its position)."""
    cid = case.get("id")
    return str(cid) if cid not in (None, "") else f"case_{index}"


def _as_list(value: Any) -> list[str]:
    if value in (None, ""):
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(v) for v in value]
    return []


# --------------------------------------------------------------------------- #
# Parsing the dispatcher / job model output (forgiving — it's LLM text)
# --------------------------------------------------------------------------- #
def _json_objects(text: str) -> list[str]:
    """Yield every balanced ``{...}`` substring, longest first.

    A greedy ``\\{.*\\}`` over-matches when the model emits any stray brace; a
    brace-depth scan isolates each real JSON object so we can try them in turn.
    """
    spans: list[str] = []
    depth = 0
    start = -1
    for i, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}" and depth > 0:
            depth -= 1
            if depth == 0 and start >= 0:
                spans.append(text[start : i + 1])
    return sorted(spans, key=len, reverse=True)


def parse_cases(raw: Any) -> list[dict[str, Any]]:
    """Coerce the dispatcher's ``test_cases`` output into a list of case dicts."""
    if isinstance(raw, list):
        return [c for c in raw if isinstance(c, dict)]
    if not isinstance(raw, str) or not raw.strip():
        return []
    text = _FENCE_RE.sub("", raw).strip()
    candidates = [text]
    array = _JSON_ARRAY_RE.search(text)
    if array:
        candidates.append(array.group(0))
    for candidate in candidates:
        try:
            data = json.loads(candidate)
        except (ValueError, TypeError):
            continue
        if isinstance(data, dict) and isinstance(data.get("cases"), list):
            data = data["cases"]
        if isinstance(data, list):
            return [c for c in data if isinstance(c, dict)]
    return []


def parse_result(raw: Any) -> dict[str, Any] | None:
    """Parse a job's JSON result string back into a dict (best effort)."""
    if isinstance(raw, dict):
        return raw
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = _FENCE_RE.sub("", raw).strip()
    candidates = [text, *_json_objects(text)]
    # First prefer an object that looks like our result contract.
    for candidate in candidates:
        try:
            data = json.loads(candidate)
        except (ValueError, TypeError):
            continue
        if isinstance(data, dict) and ("verdict" in data or "steps" in data):
            return data
    # Otherwise accept any object we could parse.
    for candidate in candidates:
        try:
            data = json.loads(candidate)
        except (ValueError, TypeError):
            continue
        if isinstance(data, dict):
            return data
    return None


def verdict_of(result: dict[str, Any] | None) -> str:
    return result.get("verdict", "") if isinstance(result, dict) else ""


# --------------------------------------------------------------------------- #
# Dependency ordering + cross-test data flow
# ------------------------------------------------------------------------- #
def order_into_waves(cases: list[dict[str, Any]]) -> list[list[int]]:
    """Group case indices into dependency waves.

    Wave 0 holds every case with no (satisfiable) ``depends_on``; each later wave
    holds cases whose dependencies are all in earlier waves. Cases within a wave
    are independent and can run in parallel.

    Unknown dependency ids are ignored (treated as already satisfied). A
    dependency cycle can't be ordered, so the still-unscheduled cases are flushed
    into a final wave — nothing is silently dropped.
    """
    id_to_idx = {case_id(c, i): i for i, c in enumerate(cases)}
    deps: dict[int, set[int]] = {}
    for i, case in enumerate(cases):
        needed = {
            id_to_idx[d]
            for d in _as_list(case.get("depends_on"))
            if d in id_to_idx and id_to_idx[d] != i
        }
        deps[i] = needed

    waves: list[list[int]] = []
    done: set[int] = set()
    while len(done) < len(cases):
        layer = [i for i in range(len(cases)) if i not in done and deps[i] <= done]
        if not layer:  # unsatisfiable (cycle): flush the remainder so we proceed
            layer = [i for i in range(len(cases)) if i not in done]
        waves.append(layer)
        done.update(layer)
    return waves


def batch_wave(
    cases: list[dict[str, Any]],
    layer: list[int],
    web_cap: int,
    api_cap: int,
) -> list[list[int]]:
    """Split one wave's case indices into concurrency-capped batches.

    Cases in a wave are independent, but launching them all at once can exhaust
    the machine (each web job is a real browser). So we chunk the wave: jobs in a
    batch run in parallel, batches run one after another. A batch holds at most
    ``web_cap`` web jobs and ``api_cap`` api jobs (a mixed batch may hold both).
    """
    batches: list[list[int]] = []
    current: list[int] = []
    web = api = 0
    for i in layer:
        is_web = str(cases[i].get("type") or "api").strip().lower() == "web"
        if current and ((is_web and web >= web_cap) or (not is_web and api >= api_cap)):
            batches.append(current)
            current, web, api = [], 0, 0
        current.append(i)
        if is_web:
            web += 1
        else:
            api += 1
    if current:
        batches.append(current)
    return batches


def resolve_inputs(case: dict[str, Any], available: dict[str, Any]) -> dict[str, Any]:
    """The subset of ``available`` upstream values this case ``consumes``."""
    return {k: available[k] for k in _as_list(case.get("consumes")) if k in available}


def collect_outputs(
    result: dict[str, Any] | None, case: dict[str, Any]
) -> dict[str, Any]:
    """The values a finished job ``produces``, taken from its ``outputs``.

    If the case declares ``produces``, only those keys are kept; otherwise every
    output the job reported is published to downstream waves.
    """
    if not isinstance(result, dict):
        return {}
    outputs = result.get("outputs")
    if not isinstance(outputs, dict):
        return {}
    declared = _as_list(case.get("produces"))
    if declared:
        return {k: v for k, v in outputs.items() if k in declared}
    return dict(outputs)
