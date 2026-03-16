# state.py
from typing import TypedDict, Any

class AgentState(TypedDict):
    requirement: str        # User's original requirement
    plan: str               # Output from plan_node
    code: str               # Output from code_node
    test_result: str        # Raw test runner output
    test_passed: bool       # Whether tests passed
    retry_count: int        # Current retry attempt number
    max_retries: int        # Maximum retries allowed
    error_message: str      # Most recent test failure message
    docs: str               # Output from doc_node
    execution_log: list     # List of {node, status, input, output, duration_ms}
    service_process: Any    # subprocess.Popen handle (None when not running)
