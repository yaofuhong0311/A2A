# agents/code_agent.py
import os
import re
import time
import anthropic
from pathlib import Path
from dotenv import load_dotenv
from state import AgentState

load_dotenv()

client = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY"),
    base_url=os.getenv("ANTHROPIC_BASE_URL"),
)

FIRST_RUN_PROMPT = """You are a software engineer. Implement the following plan exactly.

Plan:
{plan}

Rules:
- Output ONLY file contents, one file at a time
- Format: ```python\n# filename.py\n<code>\n```
- Include ALL files needed to run the service
- The service must start with: uvicorn main:app --host 0.0.0.0 --port 8000"""

RETRY_PROMPT = """You are a software engineer fixing failing tests.

Original plan:
{plan}

Previous code caused this error:
{error_message}

Fix the code. Output ALL files again (not just the changed ones).
Format: ```python\n# filename.py\n<code>\n```"""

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
