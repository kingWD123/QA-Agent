"""Live smoke test of the QA campaign pipeline (API-only, credential-free)."""

import asyncio
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Load .env (Vertex AI project/location, etc.) before importing the agent.
for line in pathlib.Path(".env").read_text(encoding="utf-8", errors="ignore").splitlines():
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        import os
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

from google.adk.runners import InMemoryRunner  # noqa: E402
from google.genai import types  # noqa: E402

from qa_campaign.agent import root_agent  # noqa: E402

REQUIREMENT = (
    "Test the public JSONPlaceholder API at https://jsonplaceholder.typicode.com. "
    "Define exactly TWO api test cases, no web cases:\n"
    "1) passant: GET /posts/1 must return 200 with a JSON body containing a "
    "'title' field.\n"
    "2) non passant: GET /posts/99999 must be rejected with 404.\n"
    "Then run them and produce the report."
)


async def main() -> None:
    runner = InMemoryRunner(agent=root_agent, app_name="qa_campaign")
    session = await runner.session_service.create_session(
        app_name="qa_campaign", user_id="smoke"
    )
    msg = types.Content(role="user", parts=[types.Part(text=REQUIREMENT)])

    async for event in runner.run_async(
        user_id="smoke", session_id=session.id, new_message=msg
    ):
        author = getattr(event, "author", "?")
        if event.content and event.content.parts:
            for part in event.content.parts:
                if getattr(part, "text", None):
                    print(f"\n[{author}] {part.text.strip()[:1500]}")
                if getattr(part, "function_call", None):
                    fc = part.function_call
                    print(f"  ({author} -> tool {fc.name})")

    final = await runner.session_service.get_session(
        app_name="qa_campaign", user_id="smoke", session_id=session.id
    )
    st = final.state
    print("\n==== STATE KEYS ====")
    print("test_cases set:", bool(st.get("test_cases")))
    print("job_results count:", len(st.get("job_results", []) or []))
    for r in st.get("job_results", []) or []:
        res = r.get("result") or {}
        print(f"  - {r.get('id')} [{r.get('category')}] verdict={res.get('verdict')}")


if __name__ == "__main__":
    asyncio.run(main())
