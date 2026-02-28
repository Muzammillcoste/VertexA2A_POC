
# ==============================================================================
# A2A Agent on Vertex AI Agent Engine
# Following: https://discuss.google.dev/t/building-bridges-deploy-agents-with-a2a-on-vertex-ai-agent-engine/264044
# ==============================================================================

# ==============================================================================
# Installation & Setup (Blog Step 1)
# ==============================================================================

# Install dependencies using uv package manager
install:
	@command -v uv >/dev/null 2>&1 || { echo "uv is not installed. Installing uv..."; curl -LsSf https://astral.sh/uv/0.8.13/install.sh | sh; source $HOME/.local/bin/env; }
	uv sync

# ==============================================================================
# Playground Targets
# ==============================================================================

# Launch local dev playground (ADK Web UI)
playground:
	@echo "==============================================================================="
	@echo "| 🚀 Starting your agent playground...                                        |"
	@echo "|                                                                             |"
	@echo "| 💡 Try asking: What is the capital of France?                               |"
	@echo "|                                                                             |"
	@echo "| 🔍 IMPORTANT: Select the 'A2A_POC' folder to interact with your agent.     |"
	@echo "==============================================================================="
	uv run adk web . --port 8501 --reload_agents

# ==============================================================================
# A2A Server Targets
# ==============================================================================

# Start the A2A server locally for testing (Blog Step 4)
A2A_PORT ?= 8001
a2a-server:
	@echo "==============================================================================="
	@echo "| Starting A2A server on port $(A2A_PORT)...                                  |"
	@echo "|                                                                             |"
	@echo "| Agent Card: http://localhost:$(A2A_PORT)/.well-known/agent-card.json         |"
	@echo "|                                                                             |"
	@echo "| Other agents can consume this agent via A2A protocol at:                    |"
	@echo "|    http://localhost:$(A2A_PORT)                                              |"
	@echo "==============================================================================="
	uv run uvicorn A2A_POC.a2a_server:a2a_app --host 0.0.0.0 --port $(A2A_PORT) --reload

# Test the agent locally using A2A protocol (Blog Step 4)
# Usage: make test-local
#        make test-local QUERY="What is the weather in Tokyo?"
test-local:
	@echo "==============================================================================="
	@echo "| Testing A2A Agent Locally (Blog Step 4)                                     |"
	@echo "==============================================================================="
	uv run python test_local_agent.py \
		$(if $(QUERY),--query "$(QUERY)")

# ==============================================================================
# Deployment Targets (Blog Step 5)
# ==============================================================================

# Deploy the agent to Vertex AI Agent Engine
# Usage: make deploy
#        make deploy STAGING_BUCKET=gs://my-bucket
deploy:
	uv run python -m A2A_POC.app_utils.deploy \
		$(if $(STAGING_BUCKET),--staging-bucket=$(STAGING_BUCKET)) \
		$(if $(DISPLAY_NAME),--display-name=$(DISPLAY_NAME))

# Update an existing deployed agent
# Usage: make update
#        make update RESOURCE_NAME=projects/.../reasoningEngines/...
update:
	uv run python -m A2A_POC.app_utils.deploy --update \
		$(if $(RESOURCE_NAME),--resource-name=$(RESOURCE_NAME)) \
		$(if $(STAGING_BUCKET),--staging-bucket=$(STAGING_BUCKET))

# Test the deployed agent (Blog Step 6)
# Usage: make test-deployed
#        make test-deployed QUERY="What is the capital of Italy?"
test-deployed:
	uv run python test_deployed_agent.py \
		$(if $(QUERY),--query "$(QUERY)") \
		$(if $(RESOURCE_NAME),--resource-name $(RESOURCE_NAME))

# ==============================================================================
# Testing & Code Quality
# ==============================================================================

# Run unit and integration tests
test:
	uv sync --dev
	uv run pytest tests/unit && uv run pytest tests/integration

# ==============================================================================
# Agent Evaluation
# ==============================================================================

# Run agent evaluation using ADK eval
# Usage: make eval [EVALSET=tests/eval/evalsets/basic.evalset.json] [EVAL_CONFIG=tests/eval/eval_config.json]
eval:
	@echo "==============================================================================="
	@echo "| Running Agent Evaluation                                                    |"
	@echo "==============================================================================="
	uv sync --dev --extra eval
	uv run adk eval ./A2A_POC $${EVALSET:-tests/eval/evalsets/basic.evalset.json} \
		$(if $(EVAL_CONFIG),--config_file_path=$(EVAL_CONFIG),$(if $(wildcard tests/eval/eval_config.json),--config_file_path=tests/eval/eval_config.json,))

# Run evaluation with all evalsets
eval-all:
	@echo "==============================================================================="
	@echo "| Running All Evalsets                                                        |"
	@echo "==============================================================================="
	@for evalset in tests/eval/evalsets/*.evalset.json; do \
		echo ""; \
		echo "▶ Running: $$evalset"; \
		$(MAKE) eval EVALSET=$$evalset || exit 1; \
	done
	@echo ""
	@echo "✅ All evalsets completed"

# Run code quality checks (codespell, ruff, ty)
lint:
	uv sync --dev --extra lint
	uv run codespell
	uv run ruff check . --diff
	uv run ruff format . --check --diff
	uv run ty check .

# ==============================================================================
# Gemini Enterprise Integration
# ==============================================================================

# Register the deployed agent to Gemini Enterprise
# Usage: make register-gemini-enterprise (interactive - will prompt for required details)
# For non-interactive use, set env vars: ID or GEMINI_ENTERPRISE_APP_ID (full GE resource name)
# Optional env vars: GEMINI_DISPLAY_NAME, GEMINI_DESCRIPTION, GEMINI_TOOL_DESCRIPTION, AGENT_ENGINE_ID
register-gemini-enterprise:
	@uvx agent-starter-pack@0.38.0 register-gemini-enterprise