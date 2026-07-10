from google.adk.agents import SequentialAgent

from qa_campaign.sub_agents.campaign_dispatcher.agent import campaign_dispatcher
from qa_campaign.sub_agents.planner_agent.agent import planner_agent
from qa_campaign.sub_agents.synthesizer_agent.agent import synthesizer_agent

qa_campaign = SequentialAgent(
    name="qa_campaign",
    description=(
        "Defines passing and non-passing tests from business requirements, runs "
        "each on its own isolated job via a parallel fan-out, and reports a "
        "business verdict with evidence."
    ),
    sub_agents=[campaign_dispatcher, planner_agent, synthesizer_agent],
)

root_agent = qa_campaign
