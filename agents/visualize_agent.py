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
