"""Live test of CHAINED cases: a value produced by one test feeds another,
in both directions (web -> api and api -> web), proving the dependency waves."""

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

# Spell the 4 cases out so the dispatcher emits the exact dependency graph.
REQUIREMENT = (
    "Define EXACTLY these four test cases with their dependencies, then run them.\n\n"
    "CHAIN A (web -> api):\n"
    "A1 id='web_read_title' type=web category=passant: open "
    "https://books.toscrape.com, read the title text of the FIRST book on the "
    "page, screenshot it. produces=['book_title'].\n"
    "A2 id='api_echo_title' type=api category=passant: GET "
    "https://postman-echo.com/get with a query param title set to the book_title "
    "from A1; assert HTTP 200 and that the response JSON args.title equals that "
    "book_title. depends_on=['web_read_title'], consumes=['book_title'].\n\n"
    "CHAIN B (api -> web):\n"
    "B1 id='api_get_uuid' type=api category=passant: GET https://httpbin.org/uuid, "
    "assert 200 and read the 'uuid' field. produces=['uuid'].\n"
    "B2 id='web_verify_uuid' type=web category=passant: navigate to "
    "https://httpbin.org/anything/<uuid> using the uuid from B1, and verify the "
    "page content contains that uuid. screenshot it. depends_on=['api_get_uuid'], "
    "consumes=['uuid'].\n\n"
    "Produce the report in Markdown and Word."
)


async def main() -> None:
    runner = InMemoryRunner(agent=root_agent, app_name="qa_campaign")
    session = await runner.session_service.create_session(
        app_name="qa_campaign", user_id="chain"
    )
    msg = types.Content(role="user", parts=[types.Part(text=REQUIREMENT)])

    async for event in runner.run_async(
        user_id="chain", session_id=session.id, new_message=msg
    ):
        author = getattr(event, "author", "?")
        if event.content and event.content.parts:
            for part in event.content.parts:
                if getattr(part, "text", None) and author == "planner_agent":
                    print(f"\n[planner] {part.text.strip()[:300]}")

    final = await runner.session_service.get_session(
        app_name="qa_campaign", user_id="chain", session_id=session.id
    )
    results = final.state.get("job_results", []) or []
    print("\n==== JOB RESULTS ====")
    for r in results:
        res = r.get("result") or {}
        outs = res.get("outputs") or {}
        print(
            f"  - {r.get('id'):20s} type={r.get('type'):3s} "
            f"depends_on={r.get('depends_on')} verdict={res.get('verdict')} "
            f"outputs={outs}"
        )


if __name__ == "__main__":
    asyncio.run(main())
