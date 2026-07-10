"""Live test of a MIXED web + API campaign running in one parallel fan-out."""

import asyncio
import os
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

for line in pathlib.Path(".env").read_text(encoding="utf-8", errors="ignore").splitlines():
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

from google.adk.runners import InMemoryRunner  # noqa: E402
from google.genai import types  # noqa: E402

from qa_campaign.agent import root_agent  # noqa: E402

REQUIREMENT = (
    "Run a MIXED QA campaign with exactly FOUR test cases — two WEB and two API. "
    "Do not add others.\n\n"
    "WEB (site under test: https://books.toscrape.com):\n"
    "1) passant: open the home page and verify it lists books (book titles/prices "
    "visible) and the page title mentions 'Books to Scrape'. Screenshot each step.\n"
    "2) non passant: open https://books.toscrape.com/this-page-does-not-exist-404 "
    "and verify the site shows a 'Not Found' / 404 error page (the request must be "
    "rejected, not show a normal catalogue). Screenshot the error.\n\n"
    "API (https://jsonplaceholder.typicode.com):\n"
    "3) passant: GET /posts/1 must return 200 with a JSON body containing 'title'.\n"
    "4) non passant: GET /posts/99999 must be rejected with 404.\n\n"
    "Define them, run them, and produce the report in Markdown and Word."
)


async def main() -> None:
    runner = InMemoryRunner(agent=root_agent, app_name="qa_campaign")
    session = await runner.session_service.create_session(
        app_name="qa_campaign", user_id="mixed"
    )
    msg = types.Content(role="user", parts=[types.Part(text=REQUIREMENT)])

    tool_calls: dict[str, int] = {}
    async for event in runner.run_async(
        user_id="mixed", session_id=session.id, new_message=msg
    ):
        author = getattr(event, "author", "?")
        if event.content and event.content.parts:
            for part in event.content.parts:
                if getattr(part, "text", None) and author in (
                    "planner_agent",
                    "synthesizer_agent",
                    "campaign_dispatcher",
                ):
                    print(f"\n[{author}] {part.text.strip()[:600]}")
                if getattr(part, "function_call", None):
                    tool_calls[author] = tool_calls.get(author, 0) + 1

    print("\n==== TOOL CALLS PER AGENT ====")
    for a, n in tool_calls.items():
        print(f"  {a}: {n}")

    final = await runner.session_service.get_session(
        app_name="qa_campaign", user_id="mixed", session_id=session.id
    )
    results = final.state.get("job_results", []) or []
    print("\n==== JOB RESULTS ====", f"({len(results)} cases)")
    for r in results:
        res = r.get("result") or {}
        ev = res.get("evidence") or []
        print(
            f"  - {r.get('id'):40s} type={r.get('type'):3s} "
            f"[{str(r.get('category')):12s}] verdict={res.get('verdict')} "
            f"evidence={len(ev)}"
        )
    shots = sorted(pathlib.Path("reports/screenshots").glob("*.png")) if pathlib.Path(
        "reports/screenshots"
    ).exists() else []
    print(f"\nscreenshots captured: {len(shots)}")
    for s in shots[-12:]:
        print("  ", s.as_posix())


if __name__ == "__main__":
    asyncio.run(main())
