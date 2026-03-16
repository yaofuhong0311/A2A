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
    lower = user_input.lower()

    # Simple keyword-based routing (no LLM overhead for routing)
    if any(kw in lower for kw in ["架构", "分析", "architecture", "analyze", "模块", "module"]):
        # Extract project path if mentioned
        import re
        path_match = re.search(r"(/[^\s]+)", user_input)
        project_path = path_match.group(1) if path_match else "."
        focus_match = re.search(r"(支付|payment|auth|user|订单|order|api)", lower)
        focus = focus_match.group(1) if focus_match else ""
        return {
            "agents": ["CodeReader", "Analyst", "Diagrammer"],
            "primary_agent": "Analyst",
            "skill": "analyze_architecture",
            "params": {"project_path": project_path, "focus": focus},
            "url": ANALYST_URL,
        }
    elif any(kw in lower for kw in ["读", "read", "文件", "file", "目录", "structure", "代码", "code"]):
        import re
        path_match = re.search(r"(/[^\s]+)", user_input)
        project_path = path_match.group(1) if path_match else "."
        return {
            "agents": ["CodeReader"],
            "primary_agent": "CodeReader",
            "skill": "read_project_structure",
            "params": {"path": project_path},
            "url": CODE_READER_URL,
        }
    else:
        # Default: full analysis
        import re
        path_match = re.search(r"(/[^\s]+)", user_input)
        project_path = path_match.group(1) if path_match else "."
        return {
            "agents": ["CodeReader", "Analyst", "Diagrammer"],
            "primary_agent": "Analyst",
            "skill": "analyze_architecture",
            "params": {"project_path": project_path, "focus": ""},
            "url": ANALYST_URL,
        }


async def execute_task(route: dict) -> str:
    """Execute the routed task and return the result."""
    payload = json.dumps({
        "skill": route["skill"],
        "params": route["params"],
    })
    return await call_agent(route["url"], payload)
