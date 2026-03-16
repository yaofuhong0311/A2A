# tests/test_a2a_imports.py
def test_a2a_sdk_imports():
    from a2a.server.apps import A2AFastAPIApplication
    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.agent_execution import AgentExecutor, RequestContext
    from a2a.server.events import EventQueue
    from a2a.server.tasks import InMemoryTaskStore
    from a2a.types import AgentCard, AgentSkill, AgentCapabilities
    from a2a.utils import new_agent_text_message
    from a2a.client import A2AClient, A2ACardResolver
    assert True

def test_common_config_imports():
    from common.config import (
        REGISTRY_PORT, CODE_READER_PORT, ANALYST_PORT, DIAGRAMMER_PORT,
        REGISTRY_URL, CODE_READER_URL, ANALYST_URL, DIAGRAMMER_URL,
        LLM_MODEL,
    )
    assert CODE_READER_PORT == 5001
    assert LLM_MODEL == "claude-sonnet-4-6"

def test_a2a_utils_imports():
    from common.a2a_utils import call_agent, call_agent_skill
    assert callable(call_agent)
    assert callable(call_agent_skill)
