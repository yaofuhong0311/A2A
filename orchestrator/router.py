# orchestrator/router.py
"""Routes user requests to appropriate agents via Registry."""
import json
import asyncio
from common.a2a_utils import call_agent
from common.config import REGISTRY_URL, ANALYST_URL, CODE_READER_URL


async def route_request(user_input: str) -> dict:
    """
    Determine which agents to involve and build the task plan.
    Returns: {"agents": [...], "primary_agent": "...", "skill": "...", "params": {...}}
    """
    import re
    lower = user_input.lower()

    # If no file path mentioned, don't trigger agent pipeline
    path_match = re.search(r"(/[^\s]+)", user_input)
    if not path_match:
        return {
            "agents": [],
            "primary_agent": None,
            "skill": "chat",
            "params": {"message": user_input},
            "url": None,
        }

    project_path = path_match.group(1)
    focus_match = re.search(r"(支付|payment|auth|user|订单|order|api)", lower)
    focus = focus_match.group(1) if focus_match else ""

    # Only route to CodeReader alone if explicitly asking to just "read/list" without analysis
    read_only = any(kw in lower for kw in ["read", "list", "只读", "只看", "show me"])
    analyze_intent = any(kw in lower for kw in ["分析", "analyze", "架构", "architecture", "画", "图", "diagram", "流程"])

    if read_only and not analyze_intent:
        return {
            "agents": ["CodeReader"],
            "primary_agent": "CodeReader",
            "skill": "read_project_structure",
            "params": {"path": project_path},
            "url": CODE_READER_URL,
        }

    # Default: full analysis + diagram
    return {
        "agents": ["CodeReader", "Analyst", "Diagrammer"],
        "primary_agent": "Analyst",
        "skill": "analyze_architecture",
        "params": {"project_path": project_path, "focus": focus},
        "url": ANALYST_URL,
    }


async def execute_task(route: dict) -> str:
    """Execute the routed task and return the result."""
    payload = json.dumps({
        "skill": route["skill"],
        "params": route["params"],
    })
    return await call_agent(route["url"], payload)
