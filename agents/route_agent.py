# agents/route_agent.py
import os
import anthropic
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY"),
    base_url=os.getenv("ANTHROPIC_BASE_URL"),
)

ROUTE_PROMPT = """Classify the user message as either "chat" or "code".

- "chat": simple Q&A, translation, explanation, general knowledge, anything conversational
- "code": build software, write code, create API, implement feature, debug program, generate a script

Reply with ONLY one word: chat or code

User message: {message}"""


def classify(message: str) -> str:
    """Return 'chat' or 'code' based on user intent."""
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=10,
        messages=[{"role": "user", "content": ROUTE_PROMPT.format(message=message)}],
    )
    raw = response.content[0].text.strip().lower()
    if "code" in raw:
        return "code"
    return "chat"
