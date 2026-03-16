# orchestrator/coordinator.py
"""Coordinator — entry point for user requests."""
import asyncio
from orchestrator.router import route_request, execute_task


async def handle_user_request(user_input: str, progress_callback=None) -> str:
    """
    Full coordination pipeline with optional progress callbacks.
    progress_callback(step: str) is called at each step.
    """
    if progress_callback:
        progress_callback("🔍 Routing request...")

    route = await route_request(user_input)

    if progress_callback:
        agents_str = " → ".join(route["agents"])
        progress_callback(f"📋 Agent plan: {agents_str}")
        progress_callback(f"🚀 Starting with {route['primary_agent']}...")

    result = await execute_task(route)

    if progress_callback:
        progress_callback("✅ Complete!")

    return result
