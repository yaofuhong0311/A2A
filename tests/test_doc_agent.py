# tests/test_doc_agent.py
from unittest.mock import patch, MagicMock
from state import AgentState
from agents.doc_agent import doc_node

def make_state(**kwargs) -> AgentState:
    return {
        "requirement": "build a hello world API", "plan": "create GET /hello",
        "code": "from fastapi import FastAPI\napp=FastAPI()",
        "test_result": "1 passed", "test_passed": True, "retry_count": 0, "max_retries": 3,
        "error_message": "", "docs": "", "execution_log": [],
        "service_process": None, **kwargs
    }

def test_doc_node_writes_docs_and_logs(tmp_path, monkeypatch):
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))
    mock_response = MagicMock()
    mock_response.content[0].text = "# Hello World API\n\n## Endpoints\n\nGET /hello"
    with patch("agents.doc_agent.client.messages.create", return_value=mock_response):
        result = doc_node(make_state())
    assert "Hello World API" in result["docs"]
    assert result["execution_log"][-1]["node"] == "doc"
