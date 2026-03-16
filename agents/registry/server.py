# agents/registry/server.py
"""Registry Agent — Agent discovery and routing."""
import json
import uvicorn
from a2a.server.apps import A2AFastAPIApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCard, AgentSkill, AgentCapabilities
from a2a.utils import new_agent_text_message
from common.config import REGISTRY_PORT, REGISTRY_URL, CODE_READER_URL, ANALYST_URL, DIAGRAMMER_URL

# Pre-registered agents (in production, agents would register themselves)
KNOWN_AGENTS = {
    "CodeReader": {
        "url": CODE_READER_URL,
        "description": "Reads and navigates codebases",
        "skills": ["read_project_structure", "read_file", "search_code", "trace_call_chain"],
    },
    "Analyst": {
        "url": ANALYST_URL,
        "description": "Analyzes code architecture and writes reports",
        "skills": ["analyze_architecture", "analyze_module", "write_report"],
    },
    "Diagrammer": {
        "url": DIAGRAMMER_URL,
        "description": "Generates Mermaid diagrams from architecture descriptions",
        "skills": ["draw_architecture", "draw_sequence", "draw_flowchart"],
    },
}


class RegistryExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        raw = context.get_user_input()
        result = self._dispatch(raw)
        await event_queue.enqueue_event(new_agent_text_message(result))

    def _dispatch(self, raw: str) -> str:
        try:
            payload = json.loads(raw)
            action = payload.get("action", "list")
        except (json.JSONDecodeError, ValueError):
            action = "list"
            payload = {}

        if action == "list":
            return json.dumps(KNOWN_AGENTS, indent=2)
        elif action == "find":
            capability = payload.get("capability", "").lower()
            matches = {
                name: info for name, info in KNOWN_AGENTS.items()
                if capability in info["description"].lower()
                or any(capability in s for s in info["skills"])
            }
            return json.dumps(matches, indent=2)
        elif action == "get":
            name = payload.get("name", "")
            info = KNOWN_AGENTS.get(name)
            return json.dumps(info, indent=2) if info else f"Agent not found: {name}"
        else:
            return json.dumps(KNOWN_AGENTS, indent=2)

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        pass


agent_card = AgentCard(
    name="Registry",
    description="Agent discovery and routing — lists available agents and their capabilities",
    url=f"{REGISTRY_URL}/",
    version="0.1.0",
    capabilities=AgentCapabilities(streaming=False),
    defaultInputModes=["text"],
    defaultOutputModes=["text"],
    skills=[
        AgentSkill(id="list", name="List Agents", description="List all registered agents", tags=[]),
        AgentSkill(id="find", name="Find Agent", description="Find agent by capability", tags=[]),
        AgentSkill(id="get", name="Get Agent", description="Get specific agent info", tags=[]),
    ],
)

app = A2AFastAPIApplication(
    agent_card=agent_card,
    http_handler=DefaultRequestHandler(RegistryExecutor(), InMemoryTaskStore()),
).build()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=REGISTRY_PORT)
