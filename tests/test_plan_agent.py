# tests/test_plan_agent.py
from unittest.mock import patch, MagicMock
from state import AgentState
from agents.plan_agent import plan_node

def make_state(**kwargs) -> AgentState:
    return {
        "requirement": "build a hello world FastAPI endpoint",
        "plan": "", "code": "", "test_result": "",
        "test_passed": False, "retry_count": 0, "max_retries": 3,
        "error_message": "", "docs": "", "execution_log": [],
        "service_process": None, **kwargs
    }

def test_plan_node_sets_plan_and_logs():
    state = make_state()
    mock_response = MagicMock()
    mock_response.content[0].text = "1. Create main.py\n2. Add GET /hello endpoint"

    with patch("agents.plan_agent.client.messages.create", return_value=mock_response):
        result = plan_node(state)

    assert "1. Create main.py" in result["plan"]
    assert len(result["execution_log"]) == 1
    assert result["execution_log"][0]["node"] == "plan"
    assert result["execution_log"][0]["status"] == "done"
