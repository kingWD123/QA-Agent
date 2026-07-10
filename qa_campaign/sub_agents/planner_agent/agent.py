from __future__ import annotations

import json
from typing import Any, AsyncGenerator

from google.adk.agents import BaseAgent, ParallelAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions
from google.genai import types

from ...config import MAX_PARALLEL_API, MAX_PARALLEL_WEB
from ...observability import logger
from . import planning
from .job import build_job_agent, job_output_key

# Read the cases the dispatcher wrote here, and publish the aggregated results
# here for the synthesizer to read.
TEST_CASES_KEY = "test_cases"
JOB_RESULTS_KEY = "job_results"
JOB_RESULTS_JSON_KEY = "job_results_json"


class PlannerAgent(BaseAgent):
    """Plan the defined test cases into dependency waves and run each wave."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        cases = planning.parse_cases(ctx.session.state.get(TEST_CASES_KEY))
        if not cases:
            yield self._note(
                "No test cases were defined, so there is nothing to run. The "
                "dispatcher must publish a JSON array of cases first."
            )
            return

        waves = planning.order_into_waves(cases)
        logger.info(
            "planner: %d case(s) ordered into %d wave(s): %s",
            len(cases),
            len(waves),
            waves,
        )
        yield self._note(
            f"Planning {len(cases)} test case(s) into {len(waves)} dependency "
            "wave(s); independent cases in a wave run in parallel, and values "
            "produced by one wave feed the next."
        )

        # Values produced so far, available to downstream waves as inputs.
        available: dict[str, Any] = {}
        for w, layer in enumerate(waves):
            async for event in self._run_wave(ctx, w, layer, cases, available):
                yield event
            # Harvest what this wave produced for the waves that follow.
            for i in layer:
                result = planning.parse_result(ctx.session.state.get(job_output_key(i)))
                available.update(planning.collect_outputs(result, cases[i]))

        results = self._aggregate(ctx, cases)
        passed = sum(
            1
            for r in results
            if planning.verdict_of(r["result"]).upper() == "PASS"
        )
        yield Event(
            author=self.name,
            actions=EventActions(
                state_delta={
                    JOB_RESULTS_KEY: results,
                    JOB_RESULTS_JSON_KEY: json.dumps(
                        results, ensure_ascii=False, indent=2, default=str
                    ),
                }
            ),
            content=types.Content(
                role="model",
                parts=[
                    types.Part(
                        text=(
                            f"All waves finished: {passed}/{len(results)} case(s) "
                            "passed. Handing the aggregated results to the "
                            "synthesizer."
                        )
                    )
                ],
            ),
        )

    async def _run_wave(
        self,
        ctx: InvocationContext,
        wave_index: int,
        layer: list[int],
        cases: list[dict[str, Any]],
        available: dict[str, Any],
    ) -> AsyncGenerator[Event, None]:
        """Run one wave in concurrency-capped batches (isolated, in parallel)."""
        batches = planning.batch_wave(
            cases, layer, MAX_PARALLEL_WEB, MAX_PARALLEL_API
        )
        if len(batches) > 1:
            yield self._note(
                f"Wave {wave_index}: {len(layer)} job(s) capped at "
                f"{MAX_PARALLEL_WEB} web / {MAX_PARALLEL_API} api at a time -> "
                f"{len(batches)} batch(es)."
            )
        for b, batch in enumerate(batches):
            jobs = [
                build_job_agent(i, cases[i], planning.resolve_inputs(cases[i], available))
                for i in batch
            ]
            # One job runs directly; several run concurrently in isolated branches.
            runner: BaseAgent = (
                jobs[0]
                if len(jobs) == 1
                else ParallelAgent(
                    name=f"qa_wave_{wave_index}_batch_{b}", sub_agents=jobs
                )
            )
            async for event in runner.run_async(ctx):
                yield event

        # A branch can come back empty if it hit a transient model/transport error
        # under concurrent load. Re-run those jobs sequentially (one clean attempt)
        # so a flaky branch doesn't silently drop a case.
        missing = [
            i
            for i in layer
            if not planning.parse_result(ctx.session.state.get(job_output_key(i)))
        ]
        if missing:
            logger.info("planner: retrying %d job(s) sequentially: %s", len(missing), missing)
            yield self._note(
                f"{len(missing)} job(s) in wave {wave_index} returned no result; "
                "retrying them sequentially."
            )
            for i in missing:
                retry_job = build_job_agent(
                    i, cases[i], planning.resolve_inputs(cases[i], available)
                )
                async for event in retry_job.run_async(ctx):
                    yield event

    def _aggregate(
        self, ctx: InvocationContext, cases: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Collect every job's parsed result for the synthesizer."""
        results: list[dict[str, Any]] = []
        for i, case in enumerate(cases):
            raw = ctx.session.state.get(job_output_key(i))
            results.append(
                {
                    "id": planning.case_id(case, i),
                    "type": case.get("type", "api"),
                    "category": case.get("category", "passant"),
                    "description": case.get("description", ""),
                    "depends_on": case.get("depends_on", []),
                    "result": planning.parse_result(raw),
                    "raw": raw,
                }
            )
        return results

    def _note(self, text: str) -> Event:
        return Event(
            author=self.name,
            content=types.Content(role="model", parts=[types.Part(text=text)]),
        )


planner_agent = PlannerAgent(
    name="planner_agent",
    description=(
        "Orders the defined test cases into dependency waves and runs each wave "
        "as an isolated parallel fan-out, passing values produced by one wave to "
        "the next, then aggregates the results."
    ),
)
