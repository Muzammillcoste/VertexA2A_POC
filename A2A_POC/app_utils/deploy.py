"""Deploy the A2A agent to Vertex AI Agent Engine (Step 5).

Follows the blog post pattern:
  https://discuss.google.dev/t/building-bridges-deploy-agents-with-a2a-on-vertex-ai-agent-engine/264044

Key points:
  - Uses client.agent_engines.create(agent=a2a_agent, config={...})
  - Uses v1beta1 API for A2A support
  - Requires a GCS staging bucket
  - Interaction via remote_agent.on_message_send() / remote_agent.on_get_task()

Usage:
    uv run python -m A2A_POC.app_utils.deploy
    uv run python -m A2A_POC.app_utils.deploy --update
    make deploy
"""

import datetime
import json
import logging
import warnings

import click
import google.auth
import vertexai
from google.genai import types

# Suppress version compatibility warnings
warnings.filterwarnings(
    "ignore", category=FutureWarning, module="google.cloud.aiplatform"
)


def write_deployment_metadata(
    remote_agent,
    metadata_file: str = "deployment_metadata.json",
) -> None:
    """Write deployment metadata to file for later use by test scripts."""
    metadata = {
        "resource_name": remote_agent.api_resource.name,
        "display_name": remote_agent.api_resource.display_name,
        "deployment_target": "agent_engine",
        "is_a2a": True,
        "deployment_timestamp": datetime.datetime.now().isoformat(),
    }
    with open(metadata_file, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    logging.info("Deployment metadata written to %s", metadata_file)


def print_deployment_success(remote_agent, location: str, project: str) -> None:
    """Print deployment success message with useful URLs."""
    resource_parts = remote_agent.api_resource.name.split("/")
    agent_engine_id = resource_parts[-1]
    project_number = resource_parts[1]

    print("\n" + chr(9989) + " Deployment successful!")
    print(f"   Resource Name: {remote_agent.api_resource.name}")
    print(f"   Display Name:  {remote_agent.api_resource.display_name}")

    sa = remote_agent.api_resource.spec.service_account
    if sa:
        print(f"   Service Account: {sa}")
    else:
        print(f"   Service Account: service-{project_number}@gcp-sa-aiplatform-re.iam.gserviceaccount.com")

    playground_url = (
        f"https://console.cloud.google.com/vertex-ai/agents/locations/{location}"
        f"/agent-engines/{agent_engine_id}/playground?project={project}"
    )
    print(f"\n   Console Playground: {playground_url}")
    print(f"\n   Test with: uv run python test_deployed_agent.py")
    print()


@click.command()
@click.option("--project", default=None, help="GCP project ID (defaults to ADC)")
@click.option("--location", default="us-central1", help="GCP region")
@click.option("--staging-bucket", default=None, help="GCS staging bucket URI (gs://...)")
@click.option("--display-name", default=None, help="Display name (defaults to agent card name)")
@click.option("--update", is_flag=True, default=False, help="Update existing agent instead of creating new")
@click.option("--resource-name", default=None, help="Resource name of existing agent to update")
def deploy(project, location, staging_bucket, display_name, update, resource_name):
    """Deploy the A2A agent to Vertex AI Agent Engine (Blog Step 5)."""

    logging.basicConfig(level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)

    # --- Resolve project (Blog Step 1) ---
    if not project:
        _, project = google.auth.default()

    # --- Resolve staging bucket ---
    if not staging_bucket:
        staging_bucket = f"gs://{project}-a2a-bucket"

    print("\n    " + "=" * 59)
    print("    |   DEPLOYING A2A AGENT TO VERTEX AI AGENT ENGINE       |")
    print("    " + "=" * 59 + "\n")

    # --- Step 1: Initialize Vertex AI ---
    click.echo("Configuration:")
    click.echo(f"   Project:        {project}")
    click.echo(f"   Location:       {location}")
    click.echo(f"   Staging Bucket: {staging_bucket}")

    vertexai.init(project=project, location=location, staging_bucket=staging_bucket)

    client = vertexai.Client(
        project=project,
        location=location,
        http_options=types.HttpOptions(
            api_version="v1beta1",
            base_url=f"https://{location}-aiplatform.googleapis.com/",
        ),
    )

    # --- Steps 2-4: Import the A2aAgent (defined in agent_engine_app.py) ---
    click.echo("\nLoading A2aAgent from A2A_POC.agent_engine_app...")
    from A2A_POC.agent_engine_app import agent_engine as a2a_agent

    agent_name = display_name or a2a_agent.agent_card.name
    click.echo(f"   Agent Name: {agent_name}")

    # --- Requirements (must match pyproject.toml) ---
    requirements = [
        "google-cloud-aiplatform[agent_engines,adk]>=1.112.0",
        "a2a-sdk>=0.3.4",
        "google-adk>=1.15.0,<2.0.0",
    ]
    click.echo(f"   Requirements: {requirements}")

    # --- Build deploy config (Blog Step 5) ---
    deploy_config = {
        "display_name": agent_name,
        "description": a2a_agent.agent_card.description,
        "requirements": requirements,
        "http_options": {
            "base_url": f"https://{location}-aiplatform.googleapis.com",
            "api_version": "v1beta1",
        },
        "staging_bucket": staging_bucket,
    }

    # --- Deploy or Update ---
    if update and resource_name:
        click.echo(f"\nUpdating existing agent: {resource_name}")
        click.echo("   This can take 3-5 minutes...")
        remote_agent = client.agent_engines.update(
            name=resource_name,
            agent=a2a_agent,
            config=deploy_config,
        )
    elif update:
        # Find existing agent by display name
        click.echo(f"\nLooking for existing agent: {agent_name}")
        existing = list(client.agent_engines.list())
        matching = [
            a for a in existing
            if a.api_resource.display_name == agent_name
        ]

        if matching:
            name = matching[0].api_resource.name
            click.echo(f"   Found: {name}")
            click.echo("   Updating... (this can take 3-5 minutes)")
            remote_agent = client.agent_engines.update(
                name=name,
                agent=a2a_agent,
                config=deploy_config,
            )
        else:
            click.echo(f"   No existing agent found with name '{agent_name}', creating new...")
            remote_agent = client.agent_engines.create(
                agent=a2a_agent,
                config=deploy_config,
            )
    else:
        click.echo(f"\nCreating new agent: {agent_name}")
        click.echo("   This can take 3-5 minutes...")
        remote_agent = client.agent_engines.create(
            agent=a2a_agent,
            config=deploy_config,
        )

    # --- Write metadata & print success ---
    write_deployment_metadata(remote_agent)
    print_deployment_success(remote_agent, location, project)

    return remote_agent


if __name__ == "__main__":
    deploy()
