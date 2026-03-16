# main.py
import sys
import os
from dotenv import load_dotenv

load_dotenv()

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

    print(f"\nStarting agent graph for: {requirement}\n")
    final_state = graph.invoke(initial_state)

    print("\n" + "="*60)
    if final_state["test_passed"]:
        print("SUCCESS - tests passed")
        print(f"   Code: output/solution/")
        print(f"   Docs: output/docs/README.md")
        print(f"   Report: output/report.html")
    else:
        print(f"FAILED after {final_state['retry_count']} retries")
        print(f"   Report: output/report.html")
    print("="*60 + "\n")

    return final_state


if __name__ == "__main__":
    req = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else 'Build a FastAPI service with a GET /hello endpoint that returns {"message": "Hello, World!"}'
    run(req)
