"""A2A local server entry point.

Runs the ADK agent locally via to_a2a() + uvicorn so you can test the
full A2A protocol flow before deploying to Vertex AI Agent Engine.

The server exposes:
  - /.well-known/agent-card.json  → Agent discovery (AgentCard)
  - /                             → A2A JSON-RPC endpoint

Usage:
    uvicorn A2A_POC.a2a_server:a2a_app --host 0.0.0.0 --port 8001 --reload

    # Or via Makefile
    make a2a-server
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env BEFORE any ADK / agent imports so env vars are available
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from google.adk.a2a.utils.agent_to_a2a import to_a2a  # noqa: E402

from A2A_POC.agent import root_agent  # noqa: E402

A2A_HOST = os.environ.get("A2A_HOST", "0.0.0.0")
A2A_PORT = int(os.environ.get("A2A_PORT", "8001"))

# Create the A2A Starlette application from the ADK agent.
# This auto-generates an agent card at /.well-known/agent-card.json
# and serves the A2A JSON-RPC endpoint at /.
a2a_app = to_a2a(
    root_agent,
    host=A2A_HOST,
    port=A2A_PORT,
)
