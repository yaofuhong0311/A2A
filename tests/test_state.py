# tests/test_state.py
from state import AgentState

def test_agent_state_has_required_keys():
    state: AgentState = {
        "requirement": "build an API",
        "plan": "",
        "code": "",
        "test_result": "",
        "test_passed": False,
        "retry_count": 0,
        "max_retries": 3,
        "error_message": "",
        "docs": "",
        "execution_log": [],
        "service_process": None,
    }
    assert state["requirement"] == "build an API"
    assert state["max_retries"] == 3
    assert state["execution_log"] == []
