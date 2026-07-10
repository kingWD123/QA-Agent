"""The synthesizer: regroups every job's result into a report with proof.

It reads the aggregated ``job_results`` the planner produced (one entry per
isolated job, each carrying the case, its verdict, every step, and the evidence
— screenshot paths for web, request/response snippets for api) and turns them
into a single shareable report saved as both Markdown and Word, with the proof
embedded.
"""

from google.adk.agents.llm_agent import Agent

from qa_campaign.config import REPORT_MODEL
from qa_campaign.sub_agents.synthesizer_agent import prompt
from qa_campaign.tools import export_report, save_report, write_excel_results

synthesizer_agent = Agent(
    model=REPORT_MODEL,
    name="synthesizer_agent",
    description=(
        "Regroups the parallel jobs' results into a business verdict and a "
        "Markdown + Word QA report with evidence for every step."
    ),
    instruction=prompt.SYNTHESIZER_AGENT_PROMPT,
    tools=[save_report, export_report, write_excel_results],
)
