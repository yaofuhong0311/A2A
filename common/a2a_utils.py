# common/a2a_utils.py
"""Utilities for calling other A2A agents."""
import uuid
import json
import httpx
from a2a.client import A2AClient, A2ACardResolver
from a2a.types import (
    SendMessageRequest, MessageSendParams,
    Message, TextPart, Task,
    SendMessageSuccessResponse,
    Role,
)


def _make_message(text: str) -> Message:
    from a2a.types import TextPart as TP
    return Message(
        messageId=str(uuid.uuid4()),
        role=Role.user,
        parts=[TP(text=text)],
    )


def _text_from_message(msg: Message) -> str:
    """Extract plain text from a Message's parts."""
    return " ".join(
        part.root.text
        for part in msg.parts
        if isinstance(part.root, TextPart)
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

        try:
            root = response.root
            if isinstance(root, SendMessageSuccessResponse):
                result = root.result
                if isinstance(result, Message):
                    return _text_from_message(result)
                if isinstance(result, Task) and result.status.message:
                    return _text_from_message(result.status.message)
        except Exception:
            pass
        return str(response)


async def call_agent_skill(base_url: str, skill: str, **params) -> str:
    """Call a specific skill on an A2A agent by encoding as JSON in message."""
    payload = json.dumps({"skill": skill, "params": params})
    return await call_agent(base_url, payload)
