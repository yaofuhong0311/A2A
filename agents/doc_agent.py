# agents/doc_agent.py
import os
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
