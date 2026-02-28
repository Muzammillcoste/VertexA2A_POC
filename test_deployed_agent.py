"""Test the deployed A2A agent on Vertex AI Agent Engine (Step 6).

Follows the blog post interaction pattern:
  https://discuss.google.dev/t/building-bridges-deploy-agents-with-a2a-on-vertex-ai-agent-engine/264044

This script:
  1. Retrieves the deployed agent from Agent Engine
  2. Sends an A2A message via on_message_send()
  3. Polls the task result via on_get_task()

Usage:
    uv run python test_deployed_agent.py
    uv run python test_deployed_agent.py --query "What is the capital of France?"
    uv run python test_deployed_agent.py --resource-name "projects/.../reasoningEngines/..."
"""

import asyncio
import json
import os
import sys

import click
import vertexai
from google.genai import types


# --- Default configuration ---
PROJECT_ID = "your-project-id"  # TODO: Replace with your project ID
LOCATION = "us-central1"
METADATA_FILE = "deployment_metadata.json"


def load_resource_name():
    """Load resource name from deployment_metadata.json if available."""
    if os.path.exists(METADATA_FILE):
        with open(METADATA_FILE) as f:
            meta = json.load(f)
        return meta.get("resource_name")
    return None


def load_project_id():
    """Try to get project ID from ADC or env."""
    try:
        import google.auth
        _, project = google.auth.default()
        if project:
            return project
    except Exception:
        pass
    return PROJECT_ID


async def test_agent(resource_name: str, query: str):
    """Send a query to the deployed A2A agent and get the result."""

    project = load_project_id()

    # --- Step 1: Initialize (Blog Step 1) ---
    vertexai.init(project=project, location=LOCATION)

    client = vertexai.Client(
        project=project,
        location=LOCATION,
        http_options=types.HttpOptions(
            api_version="v1beta1",
            base_url=f"https://{LOCATION}-aiplatform.googleapis.com/",
        ),
    )

    # --- Get the deployed agent ---
    print("=" * 60)
    print("1. Retrieving deployed agent...")
    remote_agent = client.agent_engines.get(name=resource_name)
    print(f"   Agent: {remote_agent.api_resource.display_name}")
    print(f"   Resource: {remote_agent.api_resource.name}")

    # --- Step 6: Send A2A message (Blog Step 6) ---
    print("\n" + "=" * 60)
    print(f"2. Sending A2A message: '{query}'")

    message_data = {
        "message": {
            "messageId": f"msg-{os.urandom(8).hex()}",
            "role": "user",
            "parts": [{"kind": "text", "text": query}],
        }
    }

    response = await remote_agent.on_message_send(**message_data)

    # Parse task_id from response
    task_id = None
    try:
        async for chunk in response:
            if isinstance(chunk, tuple) and len(chunk) > 0 and hasattr(chunk[0], "id"):
                task_id = chunk[0].id
                break
    except TypeError:
        # response might not be async iterable, try dict access
        if isinstance(response, dict) and "task" in response:
            task_id = response["task"]["id"]
        else:
            print(f"   Raw response: {response}")

    if task_id:
        print(f"   Task ID: {task_id}")
    else:
        print("   Could not extract task_id from response")
        print(f"   Response: {response}")
        return

    # --- Poll for result (Blog Step 6) ---
    print("\n" + "=" * 60)
    print(f"3. Getting task result for: {task_id}")

    task_data = {
        "id": task_id,
        "historyLength": 1,
    }
    result = await remote_agent.on_get_task(**task_data)

    # --- Print the answer ---
    if hasattr(result, "status"):
        print(f"   Status: {result.status.state}")

    if hasattr(result, "artifacts") and result.artifacts:
        for artifact in result.artifacts:
            if artifact.parts:
                part = artifact.parts[0]
                # Try different access patterns
                if hasattr(part, "root") and hasattr(part.root, "text"):
                    print(f"\n   Answer:\n   {part.root.text}")
                elif hasattr(part, "text"):
                    print(f"\n   Answer:\n   {part.text}")
                elif isinstance(part, dict) and "text" in part:
                    print(f"\n   Answer:\n   {part['text']}")
                else:
                    print(f"   Part: {part}")
    else:
        print(f"   Full result: {result}")

    print("\n" + "=" * 60)
    print("Done!")


@click.command()
@click.option("--resource-name", default=None, help="Full resource name of deployed agent")
@click.option("--query", default="What is the capital of France?", help="Query to send")
def main(resource_name, query):
    """Test the deployed A2A agent."""
    if not resource_name:
        resource_name = load_resource_name()

    if not resource_name:
        print("Error: No resource name provided.")
        print("Either pass --resource-name or ensure deployment_metadata.json exists.")
        sys.exit(1)

    print(f"Using resource: {resource_name}")
    asyncio.run(test_agent(resource_name, query))


if __name__ == "__main__":
    main()
