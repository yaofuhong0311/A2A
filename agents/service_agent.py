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
