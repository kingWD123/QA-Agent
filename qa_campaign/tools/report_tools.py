"""Persist QA reports to disk in several formats (Markdown, HTML, Word, PowerPoint).

The canonical report is Markdown; the other formats are rendered from it so a
single source stays consistent. Screenshots referenced as ``![alt](path)`` are
embedded into HTML/Word/PowerPoint when the image file exists.
"""

from __future__ import annotations

import datetime as _dt
import html as _html
import os
import pathlib
import re
from typing import Any

from ..config import REPORTS_DIR


def _md_rel(path: str) -> str:
    """Path for a Markdown image link: relative to the reports dir, forward slashes.

    Markdown viewers can't render absolute Windows paths with backslashes, and
    the .md lives in the reports dir, so a relative link renders correctly.
    """
    try:
        rel = os.path.relpath(os.path.abspath(path), os.path.abspath(REPORTS_DIR))
        return rel.replace("\\", "/")
    except (ValueError, OSError):
        return path.replace("\\", "/")


def _step_label(label: str) -> str:
    """Turn a screenshot filename stem into a readable step caption.

    "01_loaded" -> "Step 1 — Loaded"; "02_search_submitted" -> "Step 2 — Search submitted".
    """
    m = re.match(r"^(\d+)[ _-]+(.*)$", label)
    if m:
        desc = m.group(2).replace("_", " ").strip()
        return f"Step {int(m.group(1))} — {desc[:1].upper() + desc[1:]}"
    return label.replace("_", " ").strip()

SUPPORTED_FORMATS = ("md", "html", "docx", "pptx")


def _slug(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:60] or "report"


def _plain(text: str) -> str:
    return re.sub(r"[*_`]", "", text)


# --------------------------------------------------------------------------- #
# Markdown -> typed blocks
# --------------------------------------------------------------------------- #
def _parse_md(markdown: str) -> list[dict[str, Any]]:
    """Parse our report markdown into blocks: heading/table/image/list_item/text."""
    blocks: list[dict[str, Any]] = []
    table: list[list[str]] = []

    def flush_table() -> None:
        nonlocal table
        if table:
            blocks.append({"type": "table", "rows": table})
            table = []

    for raw in markdown.splitlines():
        line = raw.rstrip()
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if not all(set(c) <= {"-", " ", ":"} for c in cells):  # skip separator
                table.append(cells)
            continue
        flush_table()
        if not line.strip():
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            blocks.append({"type": "heading", "level": len(m.group(1)), "text": m.group(2)})
            continue
        m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)", line.strip())
        if m:
            blocks.append({"type": "image", "alt": m.group(1), "path": m.group(2)})
            continue
        if line.lstrip().startswith(("- ", "* ")):
            blocks.append({"type": "list_item", "text": line.lstrip()[2:], "indent": len(line) - len(line.lstrip())})
            continue
        blocks.append({"type": "text", "text": line})
    flush_table()
    return blocks


def _resolve_image(path: str) -> pathlib.Path | None:
    p = pathlib.Path(path)
    if p.exists():
        return p
    reports = pathlib.Path(REPORTS_DIR)
    alt = reports / path
    if alt.exists():
        return alt
    # Last resort: find by filename anywhere under the reports dir.
    name = pathlib.Path(path).name
    if name:
        for found in reports.rglob(name):
            return found
    return None


# --------------------------------------------------------------------------- #
# Renderers
# --------------------------------------------------------------------------- #
def _to_html(title: str, blocks: list[dict[str, Any]]) -> str:
    out = [
        "<!doctype html><html><head><meta charset='utf-8'>",
        f"<title>{_html.escape(title)}</title>",
        "<style>body{font-family:Segoe UI,Arial,sans-serif;max-width:960px;margin:2em auto;padding:0 1em;color:#1a1a1a}"
        "table{border-collapse:collapse;width:100%;margin:1em 0}td,th{border:1px solid #ccc;padding:6px 10px;text-align:left}"
        "th{background:#f3f4f6}img{max-width:100%;border:1px solid #ddd;border-radius:6px;margin:.5em 0}"
        "h1{border-bottom:2px solid #eee;padding-bottom:.3em}code{background:#f3f4f6;padding:1px 4px;border-radius:3px}</style>",
        "</head><body>",
    ]
    in_list = False
    for b in blocks:
        if b["type"] != "list_item" and in_list:
            out.append("</ul>")
            in_list = False
        if b["type"] == "heading":
            out.append(f"<h{b['level']}>{_html.escape(_plain(b['text']))}</h{b['level']}>")
        elif b["type"] == "table":
            rows = b["rows"]
            out.append("<table>")
            for i, row in enumerate(rows):
                tag = "th" if i == 0 else "td"
                out.append("<tr>" + "".join(f"<{tag}>{_html.escape(_plain(c))}</{tag}>" for c in row) + "</tr>")
            out.append("</table>")
        elif b["type"] == "image":
            img = _resolve_image(b["path"])
            if img:
                # Embed as a base64 data URI so the HTML is fully self-contained
                # and the images render anywhere (disk, email, served over http).
                import base64
                import mimetypes

                data = base64.b64encode(img.read_bytes()).decode()
                mime = mimetypes.guess_type(str(img))[0] or "image/png"
                cap = _html.escape(b["alt"])
                out.append(
                    f"<figure><img src='data:{mime};base64,{data}' alt='{cap}'>"
                    f"<figcaption>{cap}</figcaption></figure>"
                )
            else:
                out.append(f"<p><em>[screenshot not found: {_html.escape(b['path'])}]</em></p>")
        elif b["type"] == "list_item":
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{_html.escape(_plain(b['text']))}</li>")
        else:
            out.append(f"<p>{_html.escape(_plain(b['text']))}</p>")
    if in_list:
        out.append("</ul>")
    out.append("</body></html>")
    return "\n".join(out)


def _to_docx(title: str, blocks: list[dict[str, Any]], path: pathlib.Path) -> None:
    from docx import Document
    from docx.shared import Inches

    doc = Document()
    for b in blocks:
        if b["type"] == "heading":
            doc.add_heading(_plain(b["text"]), level=min(b["level"], 4))
        elif b["type"] == "table":
            rows = b["rows"]
            if not rows:
                continue
            t = doc.add_table(rows=len(rows), cols=len(rows[0]))
            t.style = "Light Grid Accent 1"
            for i, row in enumerate(rows):
                for j, c in enumerate(row):
                    if j < len(t.rows[i].cells):
                        t.rows[i].cells[j].text = _plain(c)
        elif b["type"] == "image":
            img = _resolve_image(b["path"])
            if img:
                try:
                    doc.add_picture(str(img), width=Inches(6))
                except Exception:  # noqa: BLE001
                    doc.add_paragraph(f"[screenshot: {img.name}]")
        elif b["type"] == "list_item":
            doc.add_paragraph(_plain(b["text"]), style="List Bullet")
        else:
            doc.add_paragraph(_plain(b["text"]))
    doc.save(str(path))


def _to_pptx(title: str, blocks: list[dict[str, Any]], path: pathlib.Path) -> None:
    from pptx import Presentation
    from pptx.util import Inches, Pt

    prs = Presentation()
    blank = prs.slide_layouts[6]
    title_layout = prs.slide_layouts[0]

    # Title slide
    s = prs.slides.add_slide(title_layout)
    s.shapes.title.text = title
    if len(s.placeholders) > 1:
        s.placeholders[1].text = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")

    def add_text_slide(heading: str, lines: list[str]) -> None:
        slide = prs.slides.add_slide(blank)
        box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.8))
        box.text_frame.text = heading
        box.text_frame.paragraphs[0].font.size = Pt(28)
        body = slide.shapes.add_textbox(Inches(0.6), Inches(1.3), Inches(8.8), Inches(5.5))
        tf = body.text_frame
        tf.word_wrap = True
        for i, ln in enumerate(lines[:14]):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = ln
            p.font.size = Pt(16)

    # Group blocks into slides: a heading starts a new slide.
    heading = title
    buffer: list[str] = []
    for b in blocks:
        if b["type"] == "heading" and b["level"] <= 2:
            if buffer:
                add_text_slide(heading, buffer)
                buffer = []
            heading = _plain(b["text"])
        elif b["type"] == "table":
            for row in b["rows"]:
                buffer.append(" | ".join(_plain(c) for c in row))
        elif b["type"] == "image":
            img = _resolve_image(b["path"])
            if buffer:
                add_text_slide(heading, buffer)
                buffer = []
            if img:
                slide = prs.slides.add_slide(blank)
                tb = slide.shapes.add_textbox(Inches(0.5), Inches(0.2), Inches(9), Inches(0.6))
                tb.text_frame.text = f"{heading} — {b['alt']}"
                try:
                    slide.shapes.add_picture(str(img), Inches(0.5), Inches(1.0), height=Inches(5.5))
                except Exception:  # noqa: BLE001
                    pass
        elif b["type"] in ("list_item", "text"):
            buffer.append(_plain(b["text"]))
    if buffer:
        add_text_slide(heading, buffer)
    prs.save(str(path))


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #
def save_report(title: str, markdown: str) -> dict[str, Any]:
    """Save a QA report as Markdown to a timestamped file under the reports dir.

    Args:
        title: Short title used in the filename, e.g. "checkout-api-smoke".
        markdown: The full report body in Markdown.

    Returns:
        ``{"ok": bool, "path": str, "message": str}``.
    """
    result = export_report(title, markdown, ["md"])
    path = next(iter(result.get("paths", [])), "")
    return {"ok": result["ok"], "path": path, "message": result["message"]}


def export_report(title: str, markdown: str, formats: list[str]) -> dict[str, Any]:
    """Save a QA report in one or more formats.

    Args:
        title: Short title used in the filenames.
        markdown: The report body in Markdown (the source of truth).
        formats: Any of "md", "html", "docx", "pptx".

    Returns:
        ``{"ok": bool, "paths": [str, ...], "message": str}``.
    """
    try:
        # If the report has no embedded images but screenshots were captured
        # during the run, append an Evidence section so every step is visible.
        if "![" not in markdown:
            try:
                from ..observability import get_screenshots

                shots = get_screenshots()
            except Exception:  # noqa: BLE001
                shots = []
            if shots:
                lines = ["", "## Evidence (screenshots per step)", ""]
                for s in shots:
                    caption = _step_label(s["label"])
                    lines.append(f"### {caption}")
                    lines.append(f"![{caption}]({_md_rel(s['path'])})")
                    lines.append("")
                markdown = markdown + "\n".join(lines)

        reports_dir = pathlib.Path(REPORTS_DIR)
        reports_dir.mkdir(parents=True, exist_ok=True)
        stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        base = reports_dir / f"{stamp}_{_slug(title)}"
        blocks = _parse_md(markdown)
        paths: list[str] = []
        errors: list[str] = []

        for fmt in formats or ["md"]:
            fmt = fmt.lower().strip()
            try:
                if fmt == "md":
                    p = base.with_suffix(".md")
                    p.write_text(markdown, encoding="utf-8")
                elif fmt == "html":
                    p = base.with_suffix(".html")
                    p.write_text(_to_html(title, blocks), encoding="utf-8")
                elif fmt == "docx":
                    p = base.with_suffix(".docx")
                    _to_docx(title, blocks, p)
                elif fmt == "pptx":
                    p = base.with_suffix(".pptx")
                    _to_pptx(title, blocks, p)
                else:
                    errors.append(f"unknown format '{fmt}'")
                    continue
                paths.append(str(p))
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{fmt}: {type(exc).__name__}: {exc}")

        ok = bool(paths)
        msg = f"Saved {len(paths)} report(s): {', '.join(pathlib.Path(p).name for p in paths)}"
        if errors:
            msg += f" | issues: {'; '.join(errors)}"
        return {"ok": ok, "paths": paths, "message": msg}
    except OSError as exc:
        return {"ok": False, "paths": [], "message": f"Could not save report: {exc}"}
