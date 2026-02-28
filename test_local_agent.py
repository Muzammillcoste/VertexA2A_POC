"""Test the A2A agent locally before deploying (Step 4).

Simulates the full A2A protocol flow locally:
  1. Sets up the A2aAgent
  2. Requests the agent card (discovery)
  3. Sends a message via on_message_send()
  4. Polls the task result via on_get_task()

Reference:
  https://discuss.google.dev/t/building-bridges-deploy-agents-with-a2a-on-vertex-ai-agent-engine/264044

Usage:
    uv run python test_local_agent.py
    uv run python test_local_agent.py --query "What is the capital of Italy?"
"""

import asyncio
import json
import os
from pathlib import Path
from pprint import pprint

import click

# Load .env BEFORE any ADK/agent imports so env vars are available
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent / ".env")


def build_get_request(data, path_params=None):
    """Create a mock HTTP GET request for local testing."""

    class MockRequest:
        def __init__(self, query_params=None, path_params=None):
            self.query_params = query_params or {}
            self.path_params = path_params or {}
            self._body = json.dumps(query_params).encode() if query_params else b"{}"

        async def json(self):
            return self.query_params

        async def body(self):
            return self._body

    return MockRequest(data, path_params)


def build_post_request(data):
    """Create a mock HTTP POST request for local testing."""

    class MockRequest:
        def __init__(self, body_data):
            self._data = body_data
            self._raw = json.dumps(body_data).encode()

        async def json(self):
            return self._data

        async def body(self):
            return self._raw

    return MockRequest(data)


async def test_local(query: str):
    """Run local A2A test flow matching the blog post Step 4."""

    # Import and set up the A2aAgent
    from A2A_POC.agent_engine_app import agent_engine as a2a_agent

    print("=" * 60)
    print("Setting up A2aAgent locally...")
    a2a_agent.set_up()
    print("   Agent ready!\n")

    # --- Test 1: Get the Agent Card (discovery) ---
    print("=" * 60)
    print("1. Requesting Agent Card (discovery)...\n")
    request = build_get_request(None)
    response = await a2a_agent.handle_authenticated_agent_card(
        request=request, context=None
    )
    pprint(response)

    # --- Test 2: Send a message ---
    print("\n" + "=" * 60)
    print(f"2. Sending message: '{query}'")

    message_data = {
        "message": {
            "messageId": f"msg-{os.urandom(8).hex()}",
            "content": [{"text": query}],
            "role": "ROLE_USER",
        },
    }

    request = build_post_request(message_data)
    response = await a2a_agent.on_message_send(request=request, context=None)

    task_id = response["task"]["id"]
    print(f"   Task ID: {task_id}")
    print(f"   Status: {response['task'].get('status', {}).get('state', 'unknown')}")

    # --- Test 3: Get the task result ---
    # Poll until the task completes (agent may need time for MCP calls)
    import time

    print("\n" + "=" * 60)
    print(f"3. Polling task result for: {task_id}")

    max_attempts = 15
    poll_interval = 3
    for attempt in range(1, max_attempts + 1):
        request = build_get_request(None, path_params={"id": task_id})
        response = await a2a_agent.on_get_task(request=request, context=None)

        state = "unknown"
        if isinstance(response, dict):
            state = response.get("status", {}).get("state", "unknown")
        elif hasattr(response, "status"):
            state = getattr(response.status, "state", "unknown")

        print(f"   Attempt {attempt}/{max_attempts}: {state}")

        if state in ("TASK_STATE_COMPLETED", "completed"):
            # Extract artifacts
            artifacts = response.get("artifacts", []) if isinstance(response, dict) else getattr(response, "artifacts", [])
            if artifacts:
                for artifact in artifacts:
                    parts = artifact.get("parts", []) if isinstance(artifact, dict) else getattr(artifact, "parts", [])
                    if parts:
                        part = parts[0]
                        text = part.get("text", "") if isinstance(part, dict) else getattr(part, "text", "")
                        if text:
                            print(f"\n   Answer:\n   {text}")
                        else:
                            print(f"   Part: {part}")
            else:
                print(f"   Response: {response}")
            break
        elif state in ("TASK_STATE_FAILED", "failed"):
            print(f"   Task failed!")
            print(f"   Response: {response}")
            break
        else:
            time.sleep(poll_interval)
    else:
        print(f"   Timed out after {max_attempts * poll_interval}s. Last response:")
        print(f"   {response}")

    print("\n" + "=" * 60)
    print("Local test complete!")


@click.command()
@click.option(
    "--query",
    default="What is the capital of France?",
    help="Query to send to the agent",
)
def main(query):
    """Test the A2A agent locally (Blog Step 4)."""
    asyncio.run(test_local(query))


if __name__ == "__main__":
    main()
