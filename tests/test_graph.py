# tests/test_graph.py
from graph import build_graph, should_retry
from state import AgentState

def make_state(**kwargs) -> AgentState:
    return {
        "requirement": "", "plan": "", "code": "", "test_result": "",
        "test_passed": False, "retry_count": 0, "max_retries": 3,
        "error_message": "", "docs": "", "execution_log": [],
        "service_process": None, **kwargs
    }

def test_should_retry_returns_fan_out_when_passed():
    assert should_retry(make_state(test_passed=True)) == "fan_out"

def test_should_retry_returns_code_when_failed_under_limit():
    assert should_retry(make_state(test_passed=False, retry_count=1, max_retries=3)) == "code_node"

def test_should_retry_returns_end_when_max_retries_hit():
    assert should_retry(make_state(test_passed=False, retry_count=3, max_retries=3)) == "end"

def test_build_graph_returns_compiled_graph():
    graph = build_graph()
    assert graph is not None
    assert hasattr(graph, "get_graph")
