# start_all.py
"""Start all A2A agent servers as background processes."""
import subprocess
import sys
import time
import signal
import httpx

from common.config import (
    REGISTRY_PORT, CODE_READER_PORT, ANALYST_PORT, DIAGRAMMER_PORT,
    REGISTRY_URL, CODE_READER_URL, ANALYST_URL, DIAGRAMMER_URL,
)

AGENTS = [
    ("Registry",     "agents.registry.server:app",     REGISTRY_PORT,     REGISTRY_URL),
    ("CodeReader",   "agents.code_reader.server:app",  CODE_READER_PORT,  CODE_READER_URL),
    ("Analyst",      "agents.analyst.server:app",      ANALYST_PORT,      ANALYST_URL),
    ("Diagrammer",   "agents.diagrammer.server:app",   DIAGRAMMER_PORT,   DIAGRAMMER_URL),
]

processes = []


def start_agent(name: str, module: str, port: int):
    print(f"  Starting {name} on port {port}...")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", module, "--host", "0.0.0.0", "--port", str(port)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return proc


def wait_for_agent(name: str, url: str, timeout: int = 15) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(f"{url}/.well-known/agent-card.json", timeout=1.0)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


def shutdown(signum=None, frame=None):
    print("\n🛑 Shutting down all agents...")
    for proc in processes:
        proc.terminate()
    sys.exit(0)


if __name__ == "__main__":
    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    print("🚀 Starting A2A Agent Marketplace...")
    for name, module, port, url in AGENTS:
        proc = start_agent(name, module, port)
        processes.append(proc)

    print("⏳ Waiting for agents to be ready...")
    all_ready = True
    for name, _, port, url in AGENTS:
        ready = wait_for_agent(name, url)
        status = "✅" if ready else "❌ (timeout)"
        print(f"  {status} {name} — {url}")
        if not ready:
            all_ready = False

    if all_ready:
        print("\n✅ All agents ready!")
        print("   Run: streamlit run app.py")
        print("   Press Ctrl+C to stop all agents\n")
    else:
        print("\n⚠️  Some agents failed to start. Check logs.")

    # Keep running
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        shutdown()
