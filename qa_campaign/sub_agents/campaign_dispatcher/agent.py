from google.adk.agents.llm_agent import Agent

from qa_campaign.config import WORKER_MODEL
from qa_campaign.sub_agents.campaign_dispatcher import prompt
from qa_campaign.tools import (
    excel_to_suite,
    load_postman_collection,
    load_test_suite,
    read_excel_tests,
)

campaign_dispatcher = Agent(
    model=WORKER_MODEL,
    name="campaign_dispatcher",
    description=(
        "Defines the QA test cases (web and API) from the requirements, labelling "
        "each case as passant (positive) or non passant (negative)."
    ),
    instruction=prompt.CAMPAIGN_DISPATCHER_PROMPT,
    output_key="test_cases",
    tools=[
        load_test_suite,
        load_postman_collection,
        read_excel_tests,
        excel_to_suite,
    ],
)
