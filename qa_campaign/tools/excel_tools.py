"""Read test cases from Excel and write results back.

The agent accepts an Excel file where each row is an API test case. Column names
are auto-detected (English & French), so most hand-made test sheets work without
configuration. Typical columns:

    name | method | endpoint | body | headers | expected_status | expected_result | contains

- ``expected_status`` (e.g. 200, 404) is used directly when present.
- otherwise ``expected_result`` decides the outcome: a value like
  pass/ok/passant means "expect a 2xx/3xx", while fail/ko/non-passant means
  "expect an error status (>= 400)" — i.e. a negative test.

Each row becomes an ``api`` case the runner / api_tester can execute.
"""

from __future__ import annotations

import json
import pathlib
from typing import Any

# header keyword -> field (first match wins, longer keywords checked first)
_FIELD_KEYWORDS: dict[str, list[str]] = {
    "id": ["test name", "test case", "scenario", "scénario", "titre", "title", "name", "nom", "cas", "case", "id", "test"],
    "method": ["method", "méthode", "methode", "verb", "verbe"],
    "url": ["endpoint", "url", "uri", "route", "path", "chemin", "lien"],
    "headers": ["headers", "header", "entêtes", "entetes", "entête", "entete"],
    "json_body": ["request body", "payload", "body", "corps", "données", "donnees", "data", "json", "requête", "requete"],
    "status": ["expected status", "status code", "code attendu", "statut attendu", "http status", "status", "statut", "code"],
    "expected_result": ["expected result", "expected", "résultat attendu", "resultat attendu", "résultat", "resultat", "attendu", "outcome", "passant", "result"],
    "body_contains": ["response contains", "contains", "contient", "réponse attendue", "reponse attendue", "assertion", "expected body"],
    "base_url": ["base url", "base_url", "baseurl", "host", "serveur", "server"],
}

_NEGATIVE = {"fail", "ko", "nok", "non-passant", "non passant", "échec", "echec", "invalid", "negative", "négatif", "negatif", "false", "ne passe pas", "fails"}
_POSITIVE = {"pass", "ok", "passant", "success", "succès", "succes", "valid", "valide", "positive", "positif", "true", "passes"}


def _norm(text: Any) -> str:
    return str(text).strip().lower() if text is not None else ""


def _detect_mapping(headers: list[str]) -> dict[str, int]:
    """Map field -> column index based on header keywords."""
    mapping: dict[str, int] = {}
    norm_headers = [_norm(h) for h in headers]
    for field, keywords in _FIELD_KEYWORDS.items():
        for kw in keywords:
            for idx, h in enumerate(norm_headers):
                if idx in mapping.values():
                    continue
                if h == kw or kw in h:
                    mapping[field] = idx
                    break
            if field in mapping:
                break
    return mapping


def _parse_json_cell(value: Any) -> Any:
    if value is None or value == "":
        return None
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(str(value))
    except (ValueError, TypeError):
        return None


def _parse_headers_cell(value: Any) -> dict[str, str]:
    if value is None or value == "":
        return {}
    parsed = _parse_json_cell(value)
    if isinstance(parsed, dict):
        return {str(k): str(v) for k, v in parsed.items()}
    out: dict[str, str] = {}
    for part in str(value).replace("\n", ";").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def _parse_status(value: Any) -> int:
    digits = "".join(ch for ch in str(value) if ch.isdigit())
    return int(digits[:3]) if len(digits) >= 3 else 0


def _read_rows(path: str, sheet: str) -> tuple[list[str], list[dict[str, Any]], list[str]]:
    import openpyxl

    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    sheet_names = wb.sheetnames
    ws = wb[sheet] if sheet and sheet in sheet_names else wb[sheet_names[0]]

    rows_iter = ws.iter_rows(values_only=True)
    headers: list[str] = []
    for row in rows_iter:
        if any(c is not None and str(c).strip() for c in row):
            headers = [str(c).strip() if c is not None else f"col{i}" for i, c in enumerate(row)]
            break

    rows: list[dict[str, Any]] = []
    for row in rows_iter:
        if not any(c is not None and str(c).strip() for c in row):
            continue
        rows.append({headers[i]: row[i] if i < len(row) else None for i in range(len(headers))})
    wb.close()
    return headers, rows, sheet_names


def read_excel_tests(path: str, sheet: str = "") -> dict[str, Any]:
    """Read an Excel test sheet and return its structure + rows for inspection.

    Args:
        path: Path to a .xlsx/.xlsm file.
        sheet: Optional sheet name (defaults to the first sheet).

    Returns:
        ``{"ok", "sheets", "headers", "detected_columns", "row_count",
        "rows" (preview, up to 50), "message"}``.
    """
    file_path = pathlib.Path(path)
    if not file_path.exists():
        return {"ok": False, "message": f"No such file: {path}", "rows": []}
    try:
        headers, rows, sheets = _read_rows(path, sheet)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "message": f"Could not read Excel: {exc}", "rows": []}

    mapping = _detect_mapping(headers)
    return {
        "ok": True,
        "sheets": sheets,
        "headers": headers,
        "detected_columns": {f: headers[i] for f, i in mapping.items()},
        "row_count": len(rows),
        "rows": rows[:50],
        "message": f"{len(rows)} row(s); detected columns: {list(mapping)}",
    }


def excel_to_suite(path: str, sheet: str = "", base_url: str = "") -> dict[str, Any]:
    """Convert an Excel test sheet into a runnable suite of ``api`` cases.

    Args:
        path: Path to a .xlsx/.xlsm file.
        sheet: Optional sheet name.
        base_url: Base URL prefixed to relative endpoints (overrides a base_url
            column if given).

    Returns:
        ``{"ok", "suite", "case_count", "message"}`` — same shape as
        ``load_test_suite``.
    """
    file_path = pathlib.Path(path)
    if not file_path.exists():
        return {"ok": False, "suite": {}, "case_count": 0, "message": f"No such file: {path}"}
    try:
        headers, rows, _ = _read_rows(path, sheet)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "suite": {}, "case_count": 0, "message": f"Could not read Excel: {exc}"}

    mapping = _detect_mapping(headers)

    def cell(row: dict[str, Any], field: str) -> Any:
        return row[headers[mapping[field]]] if field in mapping else None

    detected_base = base_url
    cases: list[dict[str, Any]] = []
    for n, row in enumerate(rows, start=1):
        url = _norm(cell(row, "url")) and str(cell(row, "url")).strip()
        if not url:
            continue
        if not detected_base and not base_url:
            b = cell(row, "base_url")
            if b:
                detected_base = str(b).strip()

        request: dict[str, Any] = {"method": (str(cell(row, "method")).strip().upper() if cell(row, "method") else "GET")}
        if url.lower().startswith(("http://", "https://")):
            request["url"] = url
        else:
            request["path"] = url
        body = _parse_json_cell(cell(row, "json_body"))
        if body is not None:
            request["json_body"] = body
        hdrs = _parse_headers_cell(cell(row, "headers"))
        if hdrs:
            request["headers"] = hdrs

        expect: dict[str, Any] = {}
        status = _parse_status(cell(row, "status")) if cell(row, "status") is not None else 0
        if status:
            expect["status"] = status
        else:
            label = _norm(cell(row, "expected_result"))
            if label in _NEGATIVE or any(w in label for w in _NEGATIVE):
                expect["outcome"] = "fail"
            elif label in _POSITIVE or any(w in label for w in _POSITIVE):
                expect["outcome"] = "pass"
            else:
                expect["outcome"] = "pass"  # default: a row is a positive test
        contains = cell(row, "body_contains")
        if contains:
            expect["body_contains"] = str(contains)

        name = cell(row, "id") or f"row{n}"
        cases.append(
            {"id": str(name).strip(), "type": "api", "description": str(name).strip(), "request": request, "expect": expect}
        )

    suite = {"name": file_path.stem, "base_url": detected_base, "cases": cases}
    return {"ok": True, "suite": suite, "case_count": len(cases), "message": f"Converted {len(cases)} row(s) to test cases"}


def write_excel_results(results: list[dict[str, Any]], output_path: str) -> dict[str, Any]:
    """Write run results back to a new Excel file (one row per case).

    Args:
        results: The ``results`` list from a suite run (each item has id, type,
            passed, checks, ...).
        output_path: Where to write the .xlsx report.

    Returns:
        ``{"ok": bool, "path": str, "passed": int, "total": int, "message": str}``.
    """
    try:
        import openpyxl

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Results"
        ws.append(["Test", "Type", "Verdict", "Checks passed", "Details"])
        passed = 0
        for r in results:
            ok = r.get("passed", False)
            passed += 1 if ok else 0
            checks = r.get("checks", [])
            n_ok = sum(1 for c in checks if c.get("passed"))
            details = "; ".join(
                f"{c['name']}: {c.get('message', '')}".strip(": ") for c in checks if not c.get("passed")
            ) or "all checks passed"
            ws.append([r.get("id", ""), r.get("type", ""), "PASS" if ok else "FAIL", f"{n_ok}/{len(checks)}", details])

        out = pathlib.Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        wb.save(str(out))
        return {"ok": True, "path": str(out), "passed": passed, "total": len(results), "message": f"Wrote {len(results)} result(s) to {out}"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "path": "", "passed": 0, "total": len(results), "message": f"Could not write Excel: {exc}"}
