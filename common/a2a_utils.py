# common/a2a_utils.py
"""Utilities for calling other A2A agents."""
import uuid
import json
import httpx
from a2a.client import A2AClient, A2ACardResolver
from a2a.types import (
    SendMessageRequest, MessageSendParams,
    Message, TextPart, Role,
)


def _make_message(text: str) -> Message:
    return Message(
        messageId=str(uuid.uuid4()),
        role=Role.user,
        parts=[TextPart(text=text)],
    )


async def call_agent(base_url: str, text: str) -> str:
    """Send a message to an A2A agent and return the response text."""
    async with httpx.AsyncClient(timeout=180.0) as http:
        resolver = A2ACardResolver(httpx_client=http, base_url=base_url)
        card = await resolver.get_agent_card()
        client = A2AClient(httpx_client=http, agent_card=card)

        request = SendMessageRequest(
            id=str(uuid.uuid4()),
            params=MessageSendParams(message=_make_message(text)),
        )
        response = await client.send_message(request)

        # Extract text from response
        try:
            result = response.root
            if hasattr(result, 'result'):
                res = result.result
                if hasattr(res, 'parts'):
                    return " ".join(
                        p.root.text for p in res.parts
                        if hasattr(p, 'root') and hasattr(p.root, 'text')
                    )
                if hasattr(res, 'status') and hasattr(res.status, 'message'):
                    msg = res.status.message
                    if msg and hasattr(msg, 'parts'):
                        return " ".join(
                            p.root.text for p in msg.parts
                            if hasattr(p, 'root') and hasattr(p.root, 'text')
                        )
        except Exception:
            pass
        return str(response)


async def call_agent_skill(base_url: str, skill: str, **params) -> str:
    """Call a specific skill on an A2A agent by encoding as JSON in message."""
    payload = json.dumps({"skill": skill, "params": params})
    return await call_agent(base_url, payload)
