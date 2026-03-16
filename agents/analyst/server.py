# agents/analyst/server.py
"""Analyst A2A Agent Server."""
import json
import uvicorn
from a2a.server.apps import A2AFastAPIApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCard, AgentSkill, AgentCapabilities
from a2a.utils import new_agent_text_message
from common.config import ANALYST_PORT, ANALYST_URL
from agents.analyst.agent import analyze_architecture, analyze_module


class AnalystExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        raw = context.get_user_input()
        result = await self._dispatch(raw)
        await event_queue.enqueue_event(new_agent_text_message(result))

    async def _dispatch(self, raw: str) -> str:
        try:
            payload = json.loads(raw)
            skill = payload.get("skill", "analyze_architecture")
            params = payload.get("params", {})
        except (json.JSONDecodeError, ValueError):
            # Plain text — treat as analyze_architecture with the text as project_path
            skill = "analyze_architecture"
            params = {"project_path": raw.strip()}

        if skill == "analyze_architecture":
            return await analyze_architecture(
                params.get("project_path", "."),
                params.get("focus", ""),
            )
        elif skill == "analyze_module":
            return await analyze_module(
                params.get("project_path", "."),
                params.get("module_name", ""),
            )
        else:
            return f"Unknown skill: {skill}"

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        pass


agent_card = AgentCard(
    name="Analyst",
    description="Analyzes code architecture using CodeReader and Diagrammer. Skills: analyze_architecture, analyze_module",
    url=f"{ANALYST_URL}/",
    version="0.1.0",
    capabilities=AgentCapabilities(streaming=False),
    defaultInputModes=["text"],
    defaultOutputModes=["text"],
    skills=[
        AgentSkill(id="analyze_architecture", name="Analyze Architecture",
                   description="Full pipeline: read → analyze → diagram → confirm", tags=[]),
        AgentSkill(id="analyze_module", name="Analyze Module",
                   description="Deep-dive analysis of a specific module", tags=[]),
    ],
)

app = A2AFastAPIApplication(
    agent_card=agent_card,
    http_handler=DefaultRequestHandler(AnalystExecutor(), InMemoryTaskStore()),
).build()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=ANALYST_PORT)
