# tests/test_code_agent.py
import os
from unittest.mock import patch, MagicMock
from state import AgentState
from agents.code_agent import code_node

def make_state(**kwargs) -> AgentState:
    return {
        "requirement": "build a hello world FastAPI endpoint",
        "plan": "1. Create main.py with GET /hello",
        "code": "", "test_result": "",
        "test_passed": False, "retry_count": 0, "max_retries": 3,
        "error_message": "", "docs": "", "execution_log": [],
        "service_process": None, **kwargs
    }

def test_code_node_writes_files_and_logs(tmp_path, monkeypatch):
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))
    state = make_state()
    mock_response = MagicMock()
    mock_response.content[0].text = (
        "```python\n# main.py\nfrom fastapi import FastAPI\napp = FastAPI()\n"
        "@app.get('/hello')\ndef hello(): return {'message': 'hello'}\n```"
    )
    with patch("agents.code_agent.client.messages.create", return_value=mock_response):
        result = code_node(state)

    assert result["code"] != ""
    assert (tmp_path / "main.py").exists()
    assert result["execution_log"][-1]["node"] == "code"

def test_code_node_includes_error_on_retry(tmp_path, monkeypatch):
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))
    state = make_state(error_message="AssertionError: expected 200 got 422", retry_count=1)
    mock_response = MagicMock()
    mock_response.content[0].text = "```python\n# main.py\npass\n```"
    with patch("agents.code_agent.client.messages.create", return_value=mock_response) as mock_create:
        code_node(state)
    call_args = mock_create.call_args[1]["messages"][0]["content"]
    assert "AssertionError" in call_args
