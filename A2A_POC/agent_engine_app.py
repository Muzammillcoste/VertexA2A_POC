"""Vertex AI Agent Engine entrypoint with native A2A support (Steps 3-4).

Uses the vertexai.preview.reasoning_engines.A2aAgent template, which
natively integrates the A2A protocol into Agent Engine:
  - Agent Engine automatically serves A2A JSON-RPC endpoints
  - The agent card URL is updated to the managed endpoint on deploy
  - Other agents can discover and call this agent via standard A2A

This file is referenced as the entrypoint during deployment.

Reference:
  https://discuss.google.dev/t/building-bridges-deploy-agents-with-a2a-on-vertex-ai-agent-engine/264044
"""

from a2a.types import AgentSkill
from vertexai.preview.reasoning_engines import A2aAgent
from vertexai.preview.reasoning_engines.templates.a2a import create_agent_card

from A2A_POC.a2a_executor import QnAAgentExecutor

# ---------------------------------------------------------------------------
# Agent Card – the "business card" other agents use to discover this agent.
# (Blog Step 3)
# ---------------------------------------------------------------------------
qna_agent_skill = AgentSkill(
    id="mcp_qa",
    name="MCP Q&A",
    description="Answer questions using MCP tools from ConnectJunction",
    tags=["mcp", "question-answering", "tools"],
    examples=["Show me available data", "What information can you retrieve?"],
)

# Create the Agent Card using the Vertex AI helper function.
# This builds an agent card compatible with Agent Engine deployment.
agent_card = create_agent_card(
    agent_name="Q&A Agent",
    description="A helpful assistant agent that can answer questions using MCP tools.",
    skills=[qna_agent_skill],
)

# ---------------------------------------------------------------------------
# A2aAgent – the native Vertex AI Agent Engine template for A2A.
# (Blog Step 4)
#
# This wraps the AgentCard and AgentExecutor together and allows you to:
#   - Test locally via set_up() + on_message_send() / on_get_task()
#   - Deploy to Agent Engine via client.agent_engines.create()
# ---------------------------------------------------------------------------
agent_engine = A2aAgent(
    agent_card=agent_card,
    agent_executor_builder=QnAAgentExecutor,
)
