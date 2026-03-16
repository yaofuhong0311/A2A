# agents/plan_agent.py
import os
import time
import anthropic
from dotenv import load_dotenv
from state import AgentState

load_dotenv()

client = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY"),
    base_url=os.getenv("ANTHROPIC_BASE_URL"),
)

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
