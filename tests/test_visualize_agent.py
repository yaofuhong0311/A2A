# tests/test_visualize_agent.py
from state import AgentState
from agents.visualize_agent import visualize_node

def make_state(**kwargs) -> AgentState:
    return {
        "requirement": "build an API", "plan": "", "code": "", "test_result": "",
        "test_passed": True, "retry_count": 0, "max_retries": 3,
        "error_message": "", "docs": "",
        "execution_log": [
            {"node": "plan", "status": "done", "input": "build an API", "output": "...", "duration_ms": 100}
        ],
        "service_process": None, **kwargs
    }

def test_visualize_node_writes_html(tmp_path, monkeypatch):
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))
    result = visualize_node(make_state())
    # report.html goes to OUTPUT_DIR/../report.html (i.e., tmp_path.parent)
    report_path = tmp_path.parent / "report.html"
    assert report_path.exists()
    assert result["execution_log"][-1]["node"] == "visualize"
