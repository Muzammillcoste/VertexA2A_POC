"""A2A AgentExecutor: bridges the A2A protocol with the ADK agent (Step 3).

Implements the a2a-sdk AgentExecutor interface, translating A2A JSON-RPC
requests into ADK Runner calls and returning results as A2A Artifacts.

Responsibilities:
  - Receive requests from the A2A server
  - Translate the user's query into a format the ADK agent understands
  - Manage the lifecycle of the task (submitted -> working -> completed)
  - Package the agent's final answer into a standard A2A Artifact

Used by:
  - Local testing via a2a_server.py
  - Production deployment via agent_engine_app.py (Vertex AI Agent Engine)

Reference:
  https://discuss.google.dev/t/building-bridges-deploy-agents-with-a2a-on-vertex-ai-agent-engine/264044
"""

import logging

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types import TaskState, TextPart, UnsupportedOperationError
from a2a.utils.errors import ServerError
from google.adk import Runner
from google.adk.artifacts import InMemoryArtifactService
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.sessions import InMemorySessionService
from google.genai import types

from A2A_POC.agent import root_agent

logger = logging.getLogger(__name__)


class QnAAgentExecutor(AgentExecutor):
    """AgentExecutor that bridges A2A protocol with the Q&A ADK agent.

    Uses lazy initialization so the Runner (and its resources) are
    only created when the first request arrives.
    """

    def __init__(self):
        """Initializes the executor with a lazy-loading pattern for efficiency."""
        self.agent = None
        self.runner = None

    def _init_agent(self):
        """Lazy initialization of the ADK Runner.

        This avoids loading the agent and its resources until the first
        request is received.
        """
        if self.agent is None:
            self.agent = root_agent
            # The Runner orchestrates the agent's execution, managing LLM calls,
            # tool execution, and state.
            self.runner = Runner(
                app_name=self.agent.name,
                agent=self.agent,
                # For this tutorial, we use in-memory services. In production,
                # you might use persistent storage like Vertex AI Memory Bank.
                artifact_service=InMemoryArtifactService(),
                session_service=InMemorySessionService(),
                memory_service=InMemoryMemoryService(),
            )

    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Processes a user query by running the ADK agent and returning the answer."""
        self._init_agent()

        query = context.get_user_input()
        updater = TaskUpdater(event_queue, context.task_id, context.context_id)

        # Update task status through its lifecycle
        await updater.submit()
        await updater.start_work()

        try:
            # Try to get an existing session, or create a new one
            session = await self.runner.session_service.get_session(
                app_name=self.runner.app_name,
                user_id="user",
                session_id=context.context_id,
            )
            if session is None:
                session = await self.runner.session_service.create_session(
                    app_name=self.runner.app_name,
                    user_id="user",
                    session_id=context.context_id,
                )
            content = types.Content(role="user", parts=[types.Part(text=query)])

            # Run the agent asynchronously. This may involve multiple LLM calls
            # and tool uses.
            async for event in self.runner.run_async(
                session_id=session.id,
                user_id="user",
                new_message=content,
            ):
                # We listen for the final response from the agent's run.
                if event.is_final_response():
                    answer_text = " ".join(
                        part.text
                        for part in event.content.parts
                        if part.text
                    )

                    # Add the answer as an A2A Artifact — the official "result"
                    # of the task.
                    await updater.add_artifact(
                        [TextPart(text=answer_text)],
                        name="answer",
                    )

                    # Mark the task as successfully completed.
                    await updater.complete()
                    break  # Exit the loop once we have the final answer.

        except Exception as e:
            # Inform the client if anything goes wrong.
            logger.error("Agent execution error: %s", e, exc_info=True)
            await updater.update_status(
                TaskState.failed,
                message=None,
            )
            raise

    async def cancel(self, context: RequestContext, event_queue: EventQueue):
        """Handles task cancellation requests.

        This simple agent doesn't support cancellation, so we raise the
        standard error to inform the client.
        """
        raise ServerError(error=UnsupportedOperationError())

    async def cancel(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Handle task cancellation (not supported)."""
        raise ServerError(error=UnsupportedOperationError())
