# A2A Agent on Vertex AI Agent Engine

Deploy an AI agent with **A2A (Agent-to-Agent) protocol** support on **Vertex AI Agent Engine**, following the official guide:
> [Building Bridges: Deploy agents with A2A on Vertex AI Agent Engine](https://discuss.google.dev/t/building-bridges-deploy-agents-with-a2a-on-vertex-ai-agent-engine/264044)

## Architecture

```
┌──────────┐       ┌───────────────────────────────────────────┐
│  Client / │  A2A  │       Vertex AI Agent Engine              │
│  Agent A  │◄─────►│  ┌──────────────────────────────────────┐ │
│           │ HTTP  │  │  A2aAgent                             │ │
└──────────┘ JSON   │  │  ├── AgentCard (discovery)            │ │
             RPC    │  │  ├── QnAAgentExecutor (bridge)        │ │
                    │  │  └── ADK LlmAgent (Gemini + Search)   │ │
                    │  └──────────────────────────────────────┘ │
                    └───────────────────────────────────────────┘
```

**Key Components:**
- **ADK LlmAgent** (`agent.py`) — Core agent logic: Gemini 2.5 Flash + Google Search
- **QnAAgentExecutor** (`a2a_executor.py`) — Bridges A2A protocol ↔ ADK Runner
- **A2aAgent** (`agent_engine_app.py`) — Vertex AI Agent Engine template with native A2A
- **AgentCard** — Discovery "business card" for other agents

## Project Structure

```
vertexa2a-poc/
├── A2A_POC/
│   ├── agent.py               # Step 2: ADK Agent (Gemini + Google Search)
│   ├── a2a_executor.py        # Step 3: AgentExecutor (A2A ↔ ADK bridge)
│   ├── agent_engine_app.py    # Step 4: A2aAgent template + AgentCard
│   ├── a2a_server.py          # Local A2A server (uvicorn)
│   ├── agent-card.json        # Static agent card for reference
│   └── app_utils/
│       ├── deploy.py          # Step 5: Deployment script
│       └── telemetry.py       # OpenTelemetry setup
├── tests/
│   ├── unit/                  # Unit tests
│   ├── integration/           # Integration tests
│   └── eval/                  # Agent evaluation
├── test_local_agent.py        # Step 4: Local A2A test
├── test_deployed_agent.py     # Step 6: Remote A2A test
├── Makefile                   # All commands
├── pyproject.toml             # Dependencies
└── .env.example               # Environment template
```

## Prerequisites

- **Python 3.10+**
- **uv** — Python package manager ([Install](https://docs.astral.sh/uv/getting-started/installation/))
- **Google Cloud SDK** — ([Install](https://cloud.google.com/sdk/docs/install))
- **Google Cloud Project** with:
  - Vertex AI API enabled
  - A GCS bucket for staging
  - Application Default Credentials configured

## Quick Start

### Step 1: Install & Configure

```bash
# Install dependencies
make install

# Authenticate with Google Cloud
gcloud auth login
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID

# Create a staging bucket (if you don't have one)
gsutil mb -l us-central1 gs://YOUR_PROJECT_ID-a2a-bucket
```

### Step 2: Test Locally (Blog Step 4)

```bash
# Option A: Test using the ADK playground UI
make playground

# Option B: Test using local A2A protocol flow
make test-local
make test-local QUERY="What is the weather in Tokyo?"

# Option C: Run the A2A server + test with curl
make a2a-server

# In another terminal:
curl http://localhost:8001/.well-known/agent-card.json
```

### Step 3: Deploy to Agent Engine (Blog Step 5)

```bash
# Deploy (creates a new agent on Vertex AI Agent Engine)
make deploy

# Or with explicit staging bucket
make deploy STAGING_BUCKET=gs://your-bucket-name

# Update existing deployment
make update
```

### Step 4: Test the Deployed Agent (Blog Step 6)

```bash
# Test with default query
make test-deployed

# Test with custom query
make test-deployed QUERY="What is the capital of Italy?"

# Test with explicit resource name
make test-deployed RESOURCE_NAME="projects/.../reasoningEngines/..."
```

## Commands Reference

| Command | Description | Blog Step |
|---------|-------------|-----------|
| `make install` | Install dependencies | Step 1 |
| `make playground` | Launch ADK web playground | — |
| `make a2a-server` | Start local A2A server | Step 4 |
| `make test-local` | Test A2A agent locally | Step 4 |
| `make deploy` | Deploy to Agent Engine | Step 5 |
| `make update` | Update existing deployment | Step 5 |
| `make test-deployed` | Test the deployed agent | Step 6 |
| `make test` | Run unit + integration tests | — |
| `make eval` | Run agent evaluation | — |
| `make lint` | Run code quality checks | — |

## How It Works (A2A Protocol Flow)

1. **Discovery**: A client requests the agent's **AgentCard** at `/.well-known/agent-card.json`
2. **Message Send**: Client sends a message via `on_message_send()` → returns a Task with `task_id`
3. **Task Processing**: The `QnAAgentExecutor` receives the request, runs the ADK agent, and produces an Artifact
4. **Result Retrieval**: Client polls `on_get_task(task_id)` to get the completed result

```
Client                        A2A Agent (Agent Engine)
  │                                    │
  │──── GET /agent-card ──────────────►│  ← Discovery
  │◄─── AgentCard JSON ───────────────│
  │                                    │
  │──── POST on_message_send ─────────►│  ← Submit task
  │◄─── Task { id, status: submitted }│
  │                                    │
  │  (agent processes with Gemini +    │
  │   Google Search...)                │
  │                                    │
  │──── GET on_get_task(id) ──────────►│  ← Poll result
  │◄─── Task { status: completed,     │
  │      artifacts: [{ text: "..." }] }│
  │                                    │
```

## Cleanup

To delete a deployed agent from Agent Engine:

```python
import vertexai
from google.genai import types

vertexai.init(project="YOUR_PROJECT", location="us-central1")
client = vertexai.Client(
    project="YOUR_PROJECT",
    location="us-central1",
    http_options=types.HttpOptions(api_version="v1beta1"),
)
client.agent_engines.delete(name="projects/.../reasoningEngines/...")
```

## Resources

- [A2A Protocol Documentation](https://a2a-protocol.org/latest/)
- [Vertex AI Agent Engine Docs](https://cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/overview)
- [ADK Documentation](https://google.github.io/adk-docs/)
- [Blog Post](https://discuss.google.dev/t/building-bridges-deploy-agents-with-a2a-on-vertex-ai-agent-engine/264044)
