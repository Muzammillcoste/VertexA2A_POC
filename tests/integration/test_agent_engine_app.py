# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Integration tests for the A2aAgent (Agent Engine App).

Tests local simulation of the A2A protocol flow:
  - set_up() initializes the agent
  - handle_authenticated_agent_card() returns the agent card
  - on_message_send() submits a task
  - on_get_task() retrieves the result
"""

import logging

import pytest


@pytest.fixture
def agent_app(monkeypatch: pytest.MonkeyPatch):
    """Fixture to create and set up the A2aAgent instance."""
    monkeypatch.setenv("INTEGRATION_TEST", "TRUE")

    from A2A_POC.agent_engine_app import agent_engine

    agent_engine.set_up()
    return agent_engine


def test_agent_card(agent_app) -> None:
    """Test that the agent card is correctly configured."""
    card = agent_app.agent_card
    assert card.name == "Q&A Agent"
    assert card.description is not None
    assert len(card.skills) > 0
    assert card.skills[0].id == "mcp_qa"
    logging.info("Agent card test passed: %s", card.name)
