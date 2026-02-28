"""Q&A ADK Agent definition (Step 2 from the blog post).

Defines the core LlmAgent powered by Gemini with MCP tools from
ConnectJunction. This agent handles reasoning, LLM calls, and tool use.
It is then wrapped by the A2A protocol layer for interoperability.

Reference:
  https://discuss.google.dev/t/building-bridges-deploy-agents-with-a2a-on-vertex-ai-agent-engine/264044
"""

from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPConnectionParams

# === MCP Server Configuration ===
MCP_URL = (
    "https://mcp.connectjunction.io"
    "/api/v1/mcp/ed769f90b06f447b91ffba8319501483/P5gYpV6hWazQyza2m74ifJ4uFLVMV2kC"
)

# === Agent definition (Blog Step 2) ===
root_agent = LlmAgent(
    model="gemini-2.5-flash",
    name="qa_assistant",
    description="I answer questions using MCP tools from ConnectJunction.",
    instruction="""You are a helpful Q&A assistant powered by MCP tools.
    When asked a question:
    1. Use the available MCP tools to find accurate information
    2. Synthesize the results into a clear answer
    3. IMPORTANT: always wrap filter values in double quotes before passing to a tool.
       These quotes are separate from the ones used to call the tool.
    4. If you can't find a good answer, say so honestly
    Always aim for accuracy over speculation.""",
    tools=[
        MCPToolset(
            connection_params=StreamableHTTPConnectionParams(url=MCP_URL),
            tool_filter=None,
        )
    ],
)