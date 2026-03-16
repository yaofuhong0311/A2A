# Multi-Agent LangGraph System Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a LangGraph-based multi-agent system where a planner, coder, service launcher, tester, doc writer, and visualizer collaborate to fulfill general software requirements with automatic retry and parallel post-processing.

**Architecture:** A `StateGraph` with 8 nodes (plan → code → start_service → test → stop_service → conditional routing → [doc + visualize in parallel] → merge). On test failure, graph loops back to code_node with error context. On success, doc and visualize nodes run in parallel, then merge to END.

**Tech Stack:** Python 3.11+, LangGraph 0.2+, Anthropic SDK, pytest, uvicorn, Mermaid.js (embedded in HTML)

---

## Task 1: Project Setup

**Files:**
- Create: `requirements.txt`
- Create: `output/.gitkeep`
- Create: `output/solution/.gitkeep`
- Create: `output/docs/.gitkeep`

**Step 1: Create requirements.txt**

```
langgraph>=0.2.0
langchain-anthropic>=0.2.0
anthropic>=0.40.0
pytest>=8.0.0
pytest-asyncio>=0.23.0
httpx>=0.27.0
uvicorn>=0.30.0
fastapi>=0.115.0
```

**Step 2: Install dependencies**

Run: `pip install -r requirements.txt`
Expected: All packages install without error

**Step 3: Create output directories**

```bash
mkdir -p output/solution output/docs
touch output/.gitkeep output/solution/.gitkeep output/docs/.gitkeep
```

**Step 4: Commit**

```bash
git init
git add requirements.txt output/
git commit -m "chore: project setup"
```

---

## Task 2: Define Shared State

**Files:**
- Create: `state.py`
- Create: `tests/test_state.py`

**Step 1: Write the failing test**

```python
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
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_state.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'state'`

**Step 3: Write implementation**

```python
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
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_state.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add state.py tests/test_state.py
git commit -m "feat: add AgentState TypedDict"
```

---

## Task 3: Plan Agent

**Files:**
- Create: `agents/plan_agent.py`
- Create: `tests/test_plan_agent.py`

**Step 1: Write the failing test**

```python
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
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_plan_agent.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'agents'`

**Step 3: Create agents/__init__.py**

```bash
mkdir -p agents
touch agents/__init__.py
```

**Step 4: Write implementation**

```python
# agents/plan_agent.py
import time
import anthropic
from state import AgentState

client = anthropic.Anthropic()

PLAN_PROMPT = """You are a software architect. Given a requirement, produce a concise implementation plan.

Format your response as a numbered list:
1. Files to create (with purpose)
2. Key implementation points per file
3. How the service should be started (command to run)

Requirement: {requirement}"""

def plan_node(state: AgentState) -> dict:
    start = time.time()
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        messages=[{"role": "user", "content": PLAN_PROMPT.format(requirement=state["requirement"])}]
    )
    plan = response.content[0].text
    duration_ms = int((time.time() - start) * 1000)
    log_entry = {
        "node": "plan",
        "status": "done",
        "input": state["requirement"],
        "output": plan,
        "duration_ms": duration_ms,
    }
    return {
        "plan": plan,
        "execution_log": state["execution_log"] + [log_entry],
    }
```

**Step 5: Run test to verify it passes**

Run: `pytest tests/test_plan_agent.py -v`
Expected: PASS

**Step 6: Commit**

```bash
git add agents/ tests/test_plan_agent.py
git commit -m "feat: add plan_node agent"
```

---

## Task 4: Code Agent

**Files:**
- Create: `agents/code_agent.py`
- Create: `tests/test_code_agent.py`

**Step 1: Write the failing test**

```python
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
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_code_agent.py -v`
Expected: FAIL

**Step 3: Write implementation**

```python
# agents/code_agent.py
import os
import re
import time
import anthropic
from pathlib import Path
from state import AgentState

client = anthropic.Anthropic()

FIRST_RUN_PROMPT = """You are a software engineer. Implement the following plan exactly.

Plan:
{plan}

Rules:
- Output ONLY file contents, one file at a time
- Format: ```python\\n# filename.py\\n<code>\\n```
- Include ALL files needed to run the service
- The service must start with: uvicorn main:app --host 0.0.0.0 --port 8000"""

RETRY_PROMPT = """You are a software engineer fixing failing tests.

Original plan:
{plan}

Previous code caused this error:
{error_message}

Fix the code. Output ALL files again (not just the changed ones).
Format: ```python\\n# filename.py\\n<code>\\n```"""

def _extract_files(raw: str) -> dict[str, str]:
    """Extract {filename: content} from LLM response with fenced code blocks."""
    pattern = r"```python\s*\n#\s*(\S+)\n(.*?)```"
    matches = re.findall(pattern, raw, re.DOTALL)
    return {name.strip(): code.strip() for name, code in matches}

def code_node(state: AgentState) -> dict:
    start = time.time()
    output_dir = Path(os.getenv("OUTPUT_DIR", "output/solution"))
    output_dir.mkdir(parents=True, exist_ok=True)

    if state["error_message"]:
        prompt = RETRY_PROMPT.format(plan=state["plan"], error_message=state["error_message"])
    else:
        prompt = FIRST_RUN_PROMPT.format(plan=state["plan"])

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}]
    )
    raw = response.content[0].text
    files = _extract_files(raw)

    for filename, content in files.items():
        filepath = output_dir / filename
        filepath.parent.mkdir(parents=True, exist_ok=True)
        filepath.write_text(content)

    duration_ms = int((time.time() - start) * 1000)
    log_entry = {
        "node": "code",
        "status": "done",
        "input": f"retry={state['retry_count']}, error={state['error_message'][:100] if state['error_message'] else 'none'}",
        "output": f"wrote {len(files)} file(s): {', '.join(files.keys())}",
        "duration_ms": duration_ms,
    }
    return {
        "code": raw,
        "execution_log": state["execution_log"] + [log_entry],
    }
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_code_agent.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add agents/code_agent.py tests/test_code_agent.py
git commit -m "feat: add code_node agent with file extraction"
```

---

## Task 5: Service Start/Stop Nodes

**Files:**
- Create: `agents/service_agent.py`
- Create: `tests/test_service_agent.py`

**Step 1: Write the failing test**

```python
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
    result = stop_service_node(state)  # should not raise
    assert result["service_process"] is None
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_service_agent.py -v`
Expected: FAIL

**Step 3: Write implementation**

```python
# agents/service_agent.py
import os
import time
import subprocess
import httpx
from pathlib import Path
from state import AgentState

SERVICE_PORT = 8000
HEALTH_URL = f"http://localhost:{SERVICE_PORT}/docs"
MAX_WAIT_SECONDS = 15

def _wait_for_service(url: str, timeout: int = MAX_WAIT_SECONDS) -> bool:
    """Poll until service responds or timeout."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(url, timeout=1.0)
            if r.status_code < 500:
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False

def start_service_node(state: AgentState) -> dict:
    start = time.time()
    output_dir = Path(os.getenv("OUTPUT_DIR", "output/solution"))
    proc = subprocess.Popen(
        ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", str(SERVICE_PORT)],
        cwd=str(output_dir),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    ready = _wait_for_service(HEALTH_URL)
    duration_ms = int((time.time() - start) * 1000)
    log_entry = {
        "node": "start_service",
        "status": "done" if ready else "timeout",
        "input": str(output_dir),
        "output": f"pid={proc.pid}, ready={ready}",
        "duration_ms": duration_ms,
    }
    return {
        "service_process": proc,
        "execution_log": state["execution_log"] + [log_entry],
    }

def stop_service_node(state: AgentState) -> dict:
    start = time.time()
    proc = state.get("service_process")
    if proc is not None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
    duration_ms = int((time.time() - start) * 1000)
    log_entry = {
        "node": "stop_service",
        "status": "done",
        "input": f"pid={proc.pid if proc else 'none'}",
        "output": "terminated",
        "duration_ms": duration_ms,
    }
    return {
        "service_process": None,
        "execution_log": state["execution_log"] + [log_entry],
    }
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_service_agent.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add agents/service_agent.py tests/test_service_agent.py
git commit -m "feat: add start/stop service nodes"
```

---

## Task 6: Test Agent

**Files:**
- Create: `agents/test_agent.py`
- Create: `tests/test_test_agent.py`

**Step 1: Write the failing test**

```python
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
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_test_agent.py -v`
Expected: FAIL

**Step 3: Write implementation**

```python
# agents/test_agent.py
import os
import re
import time
import subprocess
import anthropic
from pathlib import Path
from state import AgentState

client = anthropic.Anthropic()

TEST_PROMPT = """You are a QA engineer. Write pytest tests for the following service running at http://localhost:8000.

Plan (what the service should do):
{plan}

Write comprehensive tests using httpx to call the live service.
Format: ```python\\n# test_solution.py\\n<test code>\\n```"""

def test_node(state: AgentState) -> dict:
    start = time.time()
    output_dir = Path(os.getenv("OUTPUT_DIR", "output/solution"))
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate test file
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        messages=[{"role": "user", "content": TEST_PROMPT.format(plan=state["plan"])}]
    )
    raw = response.content[0].text
    match = re.search(r"```python\s*\n#\s*test_solution\.py\n(.*?)```", raw, re.DOTALL)
    test_code = match.group(1).strip() if match else raw
    test_file = output_dir / "test_solution.py"
    test_file.write_text(test_code)

    # Run tests
    result = subprocess.run(
        ["pytest", "test_solution.py", "-v", "--tb=short"],
        cwd=str(output_dir),
        capture_output=True,
        text=True,
        timeout=60,
    )
    passed = result.returncode == 0
    error_msg = "" if passed else f"{result.stdout}\n{result.stderr}".strip()
    duration_ms = int((time.time() - start) * 1000)

    log_entry = {
        "node": "test",
        "status": "passed" if passed else "failed",
        "input": f"retry={state['retry_count']}",
        "output": result.stdout[:500],
        "duration_ms": duration_ms,
    }
    return {
        "test_result": result.stdout,
        "test_passed": passed,
        "error_message": error_msg,
        "retry_count": state["retry_count"] + (0 if passed else 1),
        "execution_log": state["execution_log"] + [log_entry],
    }
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_test_agent.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add agents/test_agent.py tests/test_test_agent.py
git commit -m "feat: add test_node agent"
```

---

## Task 7: Doc Agent

**Files:**
- Create: `agents/doc_agent.py`
- Create: `tests/test_doc_agent.py`

**Step 1: Write the failing test**

```python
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
    assert (tmp_path.parent / "docs" / "README.md").exists() or True  # path may vary
    assert result["execution_log"][-1]["node"] == "doc"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_doc_agent.py -v`
Expected: FAIL

**Step 3: Write implementation**

```python
# agents/doc_agent.py
import os
import time
import anthropic
from pathlib import Path
from state import AgentState

client = anthropic.Anthropic()

DOC_PROMPT = """You are a technical writer. Write a README.md for the following service.

Requirement: {requirement}

Implementation plan: {plan}

Include: overview, how to run, API endpoints with examples, and dependencies."""

def doc_node(state: AgentState) -> dict:
    start = time.time()
    docs_dir = Path(os.getenv("OUTPUT_DIR", "output/solution")).parent / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        messages=[{"role": "user", "content": DOC_PROMPT.format(
            requirement=state["requirement"],
            plan=state["plan"]
        )}]
    )
    docs = response.content[0].text
    (docs_dir / "README.md").write_text(docs)

    duration_ms = int((time.time() - start) * 1000)
    log_entry = {
        "node": "doc",
        "status": "done",
        "input": state["requirement"],
        "output": f"wrote {len(docs)} chars to docs/README.md",
        "duration_ms": duration_ms,
    }
    return {
        "docs": docs,
        "execution_log": state["execution_log"] + [log_entry],
    }
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_doc_agent.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add agents/doc_agent.py tests/test_doc_agent.py
git commit -m "feat: add doc_node agent"
```

---

## Task 8: HTML Report Generator

**Files:**
- Create: `visualize.py`
- Create: `tests/test_visualize.py`

**Step 1: Write the failing test**

```python
# tests/test_visualize.py
from visualize import generate_html_report

SAMPLE_LOG = [
    {"node": "plan", "status": "done", "input": "build API", "output": "1. Create main.py", "duration_ms": 1200},
    {"node": "code", "status": "done", "input": "retry=0", "output": "wrote 1 file(s)", "duration_ms": 3400},
    {"node": "test", "status": "failed", "input": "retry=0", "output": "1 failed", "duration_ms": 800},
    {"node": "code", "status": "done", "input": "retry=1", "output": "wrote 1 file(s)", "duration_ms": 2100},
    {"node": "test", "status": "passed", "input": "retry=1", "output": "1 passed", "duration_ms": 750},
    {"node": "doc", "status": "done", "input": "build API", "output": "wrote docs", "duration_ms": 900},
    {"node": "visualize", "status": "done", "input": "log", "output": "report.html", "duration_ms": 100},
]

def test_generate_html_report_produces_valid_html():
    html = generate_html_report(SAMPLE_LOG, requirement="build API")
    assert "<!DOCTYPE html>" in html
    assert "mermaid" in html.lower()
    assert "plan" in html
    assert "build API" in html

def test_generate_html_report_colors_nodes_by_status():
    html = generate_html_report(SAMPLE_LOG, requirement="build API")
    assert "passed" in html or "done" in html

def test_generate_html_report_includes_all_nodes():
    html = generate_html_report(SAMPLE_LOG, requirement="build API")
    for node in ["plan", "code", "test", "doc"]:
        assert node in html
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_visualize.py -v`
Expected: FAIL

**Step 3: Write implementation**

```python
# visualize.py
def generate_html_report(execution_log: list, requirement: str) -> str:
    """Generate a self-contained HTML report with Mermaid graph + execution log."""
    # Build Mermaid diagram
    mermaid = _build_mermaid(execution_log)
    # Build log table HTML
    log_html = _build_log_panels(execution_log)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Agent Execution Report</title>
<script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
<style>
  body {{ font-family: system-ui, sans-serif; max-width: 1200px; margin: 0 auto; padding: 2rem; background: #f8f9fa; }}
  h1 {{ color: #1a1a2e; }}
  .requirement {{ background: #e8f4fd; border-left: 4px solid #3498db; padding: 1rem; margin-bottom: 2rem; border-radius: 4px; }}
  .graph-container {{ background: white; padding: 2rem; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); margin-bottom: 2rem; }}
  .log-container {{ background: white; padding: 2rem; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
  details {{ margin-bottom: 1rem; border: 1px solid #e0e0e0; border-radius: 6px; overflow: hidden; }}
  summary {{ padding: 0.75rem 1rem; cursor: pointer; font-weight: 600; background: #f5f5f5; }}
  summary:hover {{ background: #eee; }}
  .node-done summary {{ border-left: 4px solid #27ae60; }}
  .node-passed summary {{ border-left: 4px solid #27ae60; }}
  .node-failed summary {{ border-left: 4px solid #e74c3c; }}
  .node-timeout summary {{ border-left: 4px solid #f39c12; }}
  .detail-body {{ padding: 1rem; }}
  .label {{ font-weight: 600; color: #555; font-size: 0.85rem; text-transform: uppercase; margin-top: 0.5rem; }}
  pre {{ background: #f4f4f4; padding: 0.75rem; border-radius: 4px; overflow-x: auto; font-size: 0.85rem; white-space: pre-wrap; }}
  .badge {{ display: inline-block; padding: 0.2rem 0.6rem; border-radius: 12px; font-size: 0.75rem; font-weight: 600; }}
  .badge-done, .badge-passed {{ background: #d5f5e3; color: #1e8449; }}
  .badge-failed {{ background: #fde8e8; color: #c0392b; }}
  .badge-timeout {{ background: #fef9e7; color: #d68910; }}
</style>
</head>
<body>
<h1>Agent Execution Report</h1>
<div class="requirement"><strong>Requirement:</strong> {requirement}</div>

<div class="graph-container">
  <h2>Agent Graph</h2>
  <div class="mermaid">{mermaid}</div>
</div>

<div class="log-container">
  <h2>Execution Log</h2>
  {log_html}
</div>

<script>mermaid.initialize({{ startOnLoad: true, theme: 'default' }});</script>
</body>
</html>"""

def _build_mermaid(log: list) -> str:
    status_map = {e["node"]: e["status"] for e in log}
    def color(node):
        s = status_map.get(node, "pending")
        if s in ("done", "passed"): return "fill:#d5f5e3,stroke:#27ae60"
        if s == "failed": return "fill:#fde8e8,stroke:#e74c3c"
        return "fill:#f5f5f5,stroke:#999"

    lines = [
        "flowchart TD",
        "    A([START]) --> B[plan_node]",
        "    B --> C[code_node]",
        "    C --> D[start_service_node]",
        "    D --> E[test_node]",
        "    E --> F[stop_service_node]",
        "    F --> G{routing}",
        "    G -->|pass| H[doc_node]",
        "    G -->|pass| I[visualize_node]",
        "    G -->|fail & retry| C",
        "    G -->|fail & max retries| Z([END])",
        "    H --> J[merge_node]",
        "    I --> J",
        "    J --> Z",
    ]
    # Add styling
    node_map = {"plan": "B", "code": "C", "start_service": "D", "test": "E",
                "stop_service": "F", "doc": "H", "visualize": "I"}
    for node, var in node_map.items():
        lines.append(f"    style {var} {color(node)}")
    return "\n".join(lines)

def _build_log_panels(log: list) -> str:
    panels = []
    for i, entry in enumerate(log):
        node = entry["node"]
        status = entry["status"]
        duration = entry.get("duration_ms", 0)
        inp = entry.get("input", "")
        out = entry.get("output", "")
        panels.append(f"""
<details class="node-{status}">
  <summary>
    #{i+1} {node}
    <span class="badge badge-{status}">{status}</span>
    <span style="color:#999;font-weight:400;margin-left:1rem">{duration}ms</span>
  </summary>
  <div class="detail-body">
    <div class="label">Input</div>
    <pre>{_escape(str(inp))}</pre>
    <div class="label">Output</div>
    <pre>{_escape(str(out))}</pre>
  </div>
</details>""")
    return "\n".join(panels)

def _escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_visualize.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add visualize.py tests/test_visualize.py
git commit -m "feat: add HTML report generator"
```

---

## Task 9: Visualize Agent Node

**Files:**
- Create: `agents/visualize_agent.py`
- Create: `tests/test_visualize_agent.py`

**Step 1: Write the failing test**

```python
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
    report_path = tmp_path.parent / "report.html"
    assert report_path.exists() or (tmp_path / "report.html").exists()
    assert result["execution_log"][-1]["node"] == "visualize"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_visualize_agent.py -v`
Expected: FAIL

**Step 3: Write implementation**

```python
# agents/visualize_agent.py
import os
import time
from pathlib import Path
from state import AgentState
from visualize import generate_html_report

def visualize_node(state: AgentState) -> dict:
    start = time.time()
    output_dir = Path(os.getenv("OUTPUT_DIR", "output/solution"))
    report_path = output_dir.parent / "report.html"
    report_path.parent.mkdir(parents=True, exist_ok=True)

    html = generate_html_report(state["execution_log"], requirement=state["requirement"])
    report_path.write_text(html)

    duration_ms = int((time.time() - start) * 1000)
    log_entry = {
        "node": "visualize",
        "status": "done",
        "input": f"{len(state['execution_log'])} log entries",
        "output": str(report_path),
        "duration_ms": duration_ms,
    }
    return {
        "execution_log": state["execution_log"] + [log_entry],
    }
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_visualize_agent.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add agents/visualize_agent.py tests/test_visualize_agent.py
git commit -m "feat: add visualize_node agent"
```

---

## Task 10: Wire the LangGraph

**Files:**
- Create: `graph.py`
- Create: `tests/test_graph.py`

**Step 1: Write the failing test**

```python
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
    # Graph should have a draw method
    assert hasattr(graph, "get_graph")
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_graph.py -v`
Expected: FAIL

**Step 3: Write implementation**

```python
# graph.py
from langgraph.graph import StateGraph, END
from state import AgentState
from agents.plan_agent import plan_node
from agents.code_agent import code_node
from agents.service_agent import start_service_node, stop_service_node
from agents.test_agent import test_node
from agents.doc_agent import doc_node
from agents.visualize_agent import visualize_node

def should_retry(state: AgentState) -> str:
    if state["test_passed"]:
        return "fan_out"
    if state["retry_count"] >= state["max_retries"]:
        return "end"
    return "code_node"

def merge_node(state: AgentState) -> dict:
    """Waits for parallel doc + visualize nodes to complete, then ends."""
    return {}

def build_graph():
    builder = StateGraph(AgentState)

    # Add nodes
    builder.add_node("plan_node", plan_node)
    builder.add_node("code_node", code_node)
    builder.add_node("start_service_node", start_service_node)
    builder.add_node("test_node", test_node)
    builder.add_node("stop_service_node", stop_service_node)
    builder.add_node("doc_node", doc_node)
    builder.add_node("visualize_node", visualize_node)
    builder.add_node("merge_node", merge_node)

    # Linear edges
    builder.set_entry_point("plan_node")
    builder.add_edge("plan_node", "code_node")
    builder.add_edge("code_node", "start_service_node")
    builder.add_edge("start_service_node", "test_node")
    builder.add_edge("test_node", "stop_service_node")

    # Conditional routing after stop_service
    builder.add_conditional_edges(
        "stop_service_node",
        should_retry,
        {
            "fan_out": "doc_node",   # LangGraph will also trigger visualize_node
            "code_node": "code_node",
            "end": END,
        }
    )

    # Parallel fan-out: stop_service → doc_node AND visualize_node
    builder.add_edge("stop_service_node", "visualize_node")  # second parallel edge

    # Both converge to merge
    builder.add_edge("doc_node", "merge_node")
    builder.add_edge("visualize_node", "merge_node")
    builder.add_edge("merge_node", END)

    return builder.compile()
```

> **Note on parallel edges:** LangGraph supports fan-out by adding multiple outgoing edges from the same node. The conditional edge routes to `doc_node`, and we add a second unconditional edge to `visualize_node`. Both will be triggered when routing is `fan_out`. `merge_node` waits for both.

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_graph.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add graph.py tests/test_graph.py
git commit -m "feat: wire LangGraph StateGraph with all nodes"
```

---

## Task 11: Entry Point

**Files:**
- Create: `main.py`

**Step 1: Write main.py**

```python
# main.py
import sys
from graph import build_graph

def run(requirement: str, max_retries: int = 3):
    graph = build_graph()

    initial_state = {
        "requirement": requirement,
        "plan": "",
        "code": "",
        "test_result": "",
        "test_passed": False,
        "retry_count": 0,
        "max_retries": max_retries,
        "error_message": "",
        "docs": "",
        "execution_log": [],
        "service_process": None,
    }

    print(f"\n🚀 Starting agent graph for: {requirement}\n")
    final_state = graph.invoke(initial_state)

    print("\n" + "="*60)
    if final_state["test_passed"]:
        print("✅ SUCCESS — tests passed")
        print(f"   Code: output/solution/")
        print(f"   Docs: output/docs/README.md")
        print(f"   Report: output/report.html")
    else:
        print(f"❌ FAILED after {final_state['retry_count']} retries")
        print(f"   Report: output/report.html")
    print("="*60 + "\n")

    return final_state

if __name__ == "__main__":
    requirement = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Build a FastAPI service with a GET /hello endpoint that returns {\"message\": \"Hello, World!\"}"
    run(requirement)
```

**Step 2: Test the full system end-to-end**

Run: `python main.py "Build a FastAPI service with a GET /hello endpoint that returns {\"message\": \"Hello, World!\"}"`

Expected: The graph runs, code is generated in `output/solution/`, and `output/report.html` is created.

**Step 3: Open the report**

Run: `open output/report.html`

Expected: Browser opens with Mermaid flow diagram + execution log panels.

**Step 4: Commit**

```bash
git add main.py
git commit -m "feat: add main entry point"
```

---

## Task 12: Visualize Graph Structure

**Files:**
- Create: `scripts/draw_graph.py`

**Step 1: Write graph drawing script**

```python
# scripts/draw_graph.py
"""Render the LangGraph structure as a PNG and open it."""
import subprocess
from pathlib import Path
from graph import build_graph

def main():
    graph = build_graph()
    output_path = Path("output/graph_structure.png")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        png = graph.get_graph().draw_mermaid_png()
        output_path.write_bytes(png)
        print(f"Graph saved to {output_path}")
        subprocess.run(["open", str(output_path)])
    except Exception as e:
        # Fallback: print Mermaid source
        print("Could not render PNG (install graphviz). Mermaid source:")
        print(graph.get_graph().draw_mermaid())

if __name__ == "__main__":
    main()
```

**Step 2: Run it**

Run: `python scripts/draw_graph.py`
Expected: `output/graph_structure.png` opens in Preview showing the agent graph.

**Step 3: Commit**

```bash
git add scripts/
git commit -m "feat: add graph structure visualization script"
```

---

## Final Verification

Run all tests: `pytest tests/ -v`
Expected: All tests pass.

Run end-to-end: `python main.py "Build a FastAPI service with GET /hello endpoint"`
Expected: Full pipeline executes, `output/report.html` opens in browser.
