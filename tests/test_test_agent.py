# tests/test_test_agent.py
from unittest.mock import patch, MagicMock
from state import AgentState
from agents.test_agent import test_node

def make_state(**kwargs) -> AgentState:
    return {
        "requirement": "build a hello world API", "plan": "create GET /hello",
        "code": "from fastapi import FastAPI\napp=FastAPI()",
        "test_result": "", "test_passed": False, "retry_count": 0, "max_retries": 3,
        "error_message": "", "docs": "", "execution_log": [],
        "service_process": None, **kwargs
    }

def test_test_node_sets_passed_on_success(tmp_path, monkeypatch):
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))
    mock_llm = MagicMock()
    mock_llm.content[0].text = "```python\n# test_solution.py\ndef test_hello():\n    pass\n```"
    mock_run = MagicMock()
    mock_run.returncode = 0
    mock_run.stdout = "1 passed"
    mock_run.stderr = ""
    with patch("agents.test_agent.client.messages.create", return_value=mock_llm):
        with patch("agents.test_agent.subprocess.run", return_value=mock_run):
            result = test_node(make_state())
    assert result["test_passed"] is True
    assert result["error_message"] == ""
    assert result["retry_count"] == 0

def test_test_node_sets_failed_on_failure(tmp_path, monkeypatch):
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))
    mock_llm = MagicMock()
    mock_llm.content[0].text = "```python\n# test_solution.py\ndef test_hello():\n    assert False\n```"
    mock_run = MagicMock()
    mock_run.returncode = 1
    mock_run.stdout = "1 failed"
    mock_run.stderr = "AssertionError"
    with patch("agents.test_agent.client.messages.create", return_value=mock_llm):
        with patch("agents.test_agent.subprocess.run", return_value=mock_run):
            result = test_node(make_state())
    assert result["test_passed"] is False
    assert "AssertionError" in result["error_message"] or "failed" in result["error_message"]
    assert result["retry_count"] == 1
