# agents/code_reader/server.py
"""CodeReader A2A Agent Server."""
import json
import uvicorn
from a2a.server.apps import A2AFastAPIApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCard, AgentSkill, AgentCapabilities
from a2a.utils import new_agent_text_message

from agents.code_reader.agent import (
    read_project_structure, read_file, search_code, trace_call_chain
)
from common.config import CODE_READER_PORT, CODE_READER_URL


class CodeReaderExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        raw = context.get_user_input()
        result = self._dispatch(raw)
        await event_queue.enqueue_event(new_agent_text_message(result))

    def _dispatch(self, raw: str) -> str:
        try:
            payload = json.loads(raw)
            skill = payload.get("skill", "read_project_structure")
            params = payload.get("params", {})
        except (json.JSONDecodeError, ValueError):
            # Treat as read_project_structure with the text as path
            skill = "read_project_structure"
            params = {"path": raw.strip()}

        if skill == "read_project_structure":
            return read_project_structure(params.get("path", "."))
        elif skill == "read_file":
            return read_file(params.get("path", ""))
        elif skill == "search_code":
            return search_code(
                params.get("path", "."),
                params.get("pattern", ""),
                params.get("file_glob", "*.py"),
            )
        elif skill == "trace_call_chain":
            return trace_call_chain(
                params.get("path", "."),
                params.get("function_name", ""),
            )
        else:
            return f"Unknown skill: {skill}"

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        pass


agent_card = AgentCard(
    name="CodeReader",
    description="Reads and navigates codebases. Skills: read_project_structure, read_file, search_code, trace_call_chain",
    url=f"{CODE_READER_URL}/",
    version="0.1.0",
    defaultInputModes=["text"],
    defaultOutputModes=["text"],
    capabilities=AgentCapabilities(streaming=False),
    skills=[
        AgentSkill(id="read_project_structure", name="Read Project Structure",
                   description="Scan and return directory tree", tags=[]),
        AgentSkill(id="read_file", name="Read File",
                   description="Read contents of a file", tags=[]),
        AgentSkill(id="search_code", name="Search Code",
                   description="Search for patterns in code files", tags=[]),
        AgentSkill(id="trace_call_chain", name="Trace Call Chain",
                   description="Find function definitions and callers", tags=[]),
    ],
)

app = A2AFastAPIApplication(
    agent_card=agent_card,
    http_handler=DefaultRequestHandler(CodeReaderExecutor(), InMemoryTaskStore()),
).build()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=CODE_READER_PORT)
