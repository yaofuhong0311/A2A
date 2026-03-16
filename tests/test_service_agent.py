# tests/test_service_agent.py
from unittest.mock import patch, MagicMock
from state import AgentState
from agents.service_agent import start_service_node, stop_service_node

def make_state(**kwargs) -> AgentState:
    return {
        "requirement": "", "plan": "", "code": "", "test_result": "",
        "test_passed": False, "retry_count": 0, "max_retries": 3,
        "error_message": "", "docs": "", "execution_log": [],
        "service_process": None, **kwargs
    }

def test_start_service_node_launches_process(tmp_path, monkeypatch):
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))
    mock_proc = MagicMock()
    with patch("agents.service_agent.subprocess.Popen", return_value=mock_proc) as mock_popen:
        with patch("agents.service_agent._wait_for_service", return_value=True):
            result = start_service_node(make_state())
    mock_popen.assert_called_once()
    assert result["service_process"] is mock_proc
    assert result["execution_log"][-1]["node"] == "start_service"

def test_stop_service_node_terminates_process():
    mock_proc = MagicMock()
    state = make_state(service_process=mock_proc)
    result = stop_service_node(state)
    mock_proc.terminate.assert_called_once()
    assert result["service_process"] is None
    assert result["execution_log"][-1]["node"] == "stop_service"

def test_stop_service_node_handles_no_process():
    state = make_state(service_process=None)
    result = stop_service_node(state)
    assert result["service_process"] is None
