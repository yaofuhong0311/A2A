# agents/diagrammer/server.py
"""Diagrammer A2A Agent Server."""
import json
import uvicorn
from a2a.server.apps import A2AFastAPIApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCard, AgentSkill, AgentCapabilities
from a2a.utils import new_agent_text_message
from common.config import DIAGRAMMER_PORT, DIAGRAMMER_URL
from agents.diagrammer.agent import draw_architecture, draw_sequence, draw_flowchart


class DiagrammerExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        raw = context.get_user_input()
        result = self._dispatch(raw)
        await event_queue.enqueue_event(new_agent_text_message(result))

    def _dispatch(self, raw: str) -> str:
        try:
            payload = json.loads(raw)
            skill = payload.get("skill", "draw_architecture")
            params = payload.get("params", {})
        except (json.JSONDecodeError, ValueError):
            skill = "draw_architecture"
            params = {"analysis": raw}

        if skill == "draw_architecture":
            return draw_architecture(
                params.get("analysis", ""),
                params.get("project_path", ""),
                params.get("focus", ""),
                params.get("revision_feedback", ""),
            )
        elif skill == "draw_sequence":
            return draw_sequence(
                params.get("description", ""),
                params.get("actors", ""),
            )
        elif skill == "draw_flowchart":
            return draw_flowchart(params.get("description", ""))
        else:
            return f"Unknown skill: {skill}"

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        pass


agent_card = AgentCard(
    name="Diagrammer",
    description="Generates Mermaid diagrams. Skills: draw_architecture, draw_sequence, draw_flowchart",
    url=f"{DIAGRAMMER_URL}/",
    version="0.1.0",
    capabilities=AgentCapabilities(streaming=False),
    defaultInputModes=["text"],
    defaultOutputModes=["text"],
    skills=[
        AgentSkill(id="draw_architecture", name="Draw Architecture",
                   description="Generate Mermaid architecture diagram", tags=[]),
        AgentSkill(id="draw_sequence", name="Draw Sequence",
                   description="Generate Mermaid sequence diagram", tags=[]),
        AgentSkill(id="draw_flowchart", name="Draw Flowchart",
                   description="Generate Mermaid flowchart", tags=[]),
    ],
)

app = A2AFastAPIApplication(
    agent_card=agent_card,
    http_handler=DefaultRequestHandler(DiagrammerExecutor(), InMemoryTaskStore()),
).build()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=DIAGRAMMER_PORT)
