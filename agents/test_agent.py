# agents/test_agent.py
import os
import re
import time
import subprocess
import anthropic
from pathlib import Path
from dotenv import load_dotenv
from state import AgentState

load_dotenv()

client = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY"),
    base_url=os.getenv("ANTHROPIC_BASE_URL"),
)

TEST_PROMPT = """You are a QA engineer. Write pytest tests for the following service running at http://localhost:8000.

Plan (what the service should do):
{plan}

Write comprehensive tests using httpx to call the live service.
Format: ```python\n# test_solution.py\n<test code>\n```"""

def test_node(state: AgentState) -> dict:
    start = time.time()
    output_dir = Path(os.getenv("OUTPUT_DIR", "output/solution"))
    output_dir.mkdir(parents=True, exist_ok=True)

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

# Prevent pytest from collecting test_node as a test case
test_node.__test__ = False
