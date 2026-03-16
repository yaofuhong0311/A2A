# Multi-Agent System Design

**Date:** 2026-03-16
**Status:** Approved

## Overview

A LangGraph-based multi-agent system where agents collaborate to fulfill general software requirements through a Plan → Code → Test pipeline with automatic retry and parallel post-processing.

## Architecture

### Graph Structure

```
START
  ↓
[plan_node]          — Analyze requirement, output structured plan
  ↓
[code_node]          — Write code (carries error message on retry)
  ↓
[start_service_node] — Launch service via subprocess (uvicorn)
  ↓
[test_node]          — Generate and run tests (pytest / httpx against live service)
  ↓
[stop_service_node]  — Shut down service (always runs, pass or fail)
  ↓
Conditional routing:
  ├─ fail & retries remain → [code_node]  (retry loop)
  ├─ fail & max retries hit → END          (failure report)
  └─ pass                  → fan-out
                                ├─ [doc_node]        — Write README + API docs
                                └─ [visualize_node]  — Generate HTML report
                            ↓
                        [merge_node]                 — Wait for both
                            ↓
                           END
```

### Shared State

```python
class AgentState(TypedDict):
    requirement: str       # User's original requirement
    plan: str              # Output from plan_node
    code: str              # Output from code_node
    test_result: str       # Raw test output
    test_passed: bool      # Whether tests passed
    retry_count: int       # Current retry attempt
    max_retries: int       # Max retries allowed (default: 3)
    error_message: str     # Most recent test failure error
    docs: str              # Output from doc_node
    execution_log: list    # Per-node log entries for HTML report
```

## Agent Node Responsibilities

### plan_node
- Input: `requirement`
- Calls Claude API to produce a structured plan: files to create, each file's purpose, key implementation points
- Output: writes `state["plan"]`

### code_node
- Input: `plan` + `error_message` (non-empty on retry)
- First run: implements from scratch per plan
- Retry: fixes code based on error message
- Output: writes code to `output/solution/`, updates `state["code"]`

### start_service_node
- Launches the generated service via `subprocess` (e.g., `uvicorn main:app --port 8000`)
- Stores process handle in state for later cleanup
- Waits for service to be ready (health check)

### test_node
- Calls Claude API to generate pytest test file targeting the live service
- Executes tests via `subprocess`
- Sets `test_passed`, `test_result`, `error_message`, increments `retry_count`

### stop_service_node
- Terminates the subprocess started by `start_service_node`
- Always runs (success or failure path)

### doc_node (parallel)
- Input: `plan` + `code`
- Calls Claude API to generate README.md + API reference
- Output: writes to `output/docs/`

### visualize_node (parallel)
- Input: `execution_log` + LangGraph Mermaid export
- Generates a self-contained `output/report.html`:
  - Top: Mermaid.js flow diagram with nodes colored by status (green/red/gray)
  - Bottom: collapsible panels per node showing input/output/duration

### merge_node
- Waits for both `doc_node` and `visualize_node` to complete
- Transitions to END

## Conditional Routing

```python
def should_retry(state: AgentState) -> str:
    if state["test_passed"]:
        return "fan_out"
    if state["retry_count"] >= state["max_retries"]:
        return "end"
    return "code_node"
```

## Technology Stack

| Component | Technology |
|-----------|-----------|
| Framework | Python + LangGraph |
| LLM | Claude API (claude-sonnet-4-6) |
| Service launch | subprocess + uvicorn |
| Test execution | subprocess + pytest |
| Parallel nodes | LangGraph fan-out |
| Report | Self-contained HTML (Mermaid.js + execution log) |

## Directory Structure

```
agent2agent/
├── agents/
│   ├── plan_agent.py
│   ├── code_agent.py
│   ├── test_agent.py
│   └── doc_agent.py
├── graph.py          # StateGraph definition + conditional routing
├── state.py          # AgentState TypedDict
├── visualize.py      # HTML report generator
├── main.py           # Entry point
├── output/           # Generated code, docs, report.html
│   ├── solution/
│   └── docs/
└── docs/plans/       # Design documents
```

## Success Criteria

- Given a natural language software requirement, the system produces working code that passes its own generated tests
- On test failure, code agent automatically retries with error context (up to 3 times)
- After success, documentation and HTML execution report are generated in parallel
- HTML report shows the full graph structure and per-node execution details
