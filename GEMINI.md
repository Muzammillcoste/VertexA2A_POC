# Coding Agent Guide

## Reference Documentation

- **Blog Post**: https://discuss.google.dev/t/building-bridges-deploy-agents-with-a2a-on-vertex-ai-agent-engine/264044
- **A2A Protocol**: https://a2a-protocol.org/latest/
- **ADK Docs**: https://google.github.io/adk-docs/
- **Agent Engine Docs**: https://cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/overview

---

## Architecture

This project implements a Q&A agent with A2A support on Vertex AI Agent Engine:

1. **agent.py** — ADK LlmAgent with Gemini 2.5 Flash + Google Search (Blog Step 2)
2. **a2a_executor.py** — QnAAgentExecutor bridges A2A ↔ ADK (Blog Step 3)
3. **agent_engine_app.py** — A2aAgent template + AgentCard (Blog Steps 3-4)
4. **a2a_server.py** — Local A2A server for testing
5. **app_utils/deploy.py** — Deploy to Agent Engine (Blog Step 5)

## Development Commands

| Command | Purpose |
|---------|---------|
| `make install` | Install dependencies |
| `make playground` | Interactive local testing (ADK Web UI) |
| `make a2a-server` | Start local A2A server |
| `make test-local` | Test A2A locally (Blog Step 4) |
| `make deploy` | Deploy to Agent Engine (Blog Step 5) |
| `make test-deployed` | Test deployed agent (Blog Step 6) |
| `make test` | Run unit and integration tests |
| `make eval` | Run evaluation against evalsets |
| `make lint` | Check code quality |

---

## Operational Guidelines for Coding Agents

- **Code preservation**: Only modify code directly targeted by the user's request. Preserve all surrounding code, config values (e.g., `model`), comments, and formatting.
- **NEVER change the model** unless explicitly asked. Use `gemini-3-flash-preview` or `gemini-3-pro-preview` for new agents.
- **Model 404 errors**: Fix `GOOGLE_CLOUD_LOCATION` (e.g., `global` instead of `us-central1`), not the model name.
- **ADK tool imports**: Import the tool instance, not the module: `from google.adk.tools.load_web_page import load_web_page`
- **Run Python with `uv`**: `uv run python script.py`. Run `make install` first.
- **Stop on repeated errors**: If the same error appears 3+ times, fix the root cause instead of retrying.
- **Terraform conflicts** (Error 409): Use `terraform import` instead of retrying creation.
