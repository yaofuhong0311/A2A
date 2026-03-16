# agents/diagrammer/agent.py
"""Diagrammer Agent — Mermaid diagram generation."""
import os
import re
import anthropic
from dotenv import load_dotenv
from common.config import LLM_MODEL

load_dotenv()

llm = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY"),
    base_url=os.getenv("ANTHROPIC_BASE_URL"),
)


def _call_llm(prompt: str) -> str:
    resp = llm.messages.create(
        model=LLM_MODEL,
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}]
    )
    return resp.content[0].text


def draw_architecture(analysis: str, project_path: str = "", focus: str = "", revision_feedback: str = "") -> str:
    """Generate a Mermaid architecture diagram."""
    revision_note = f"\n\nPrevious diagram was rejected. Feedback: {revision_feedback}\nPlease fix these issues." if revision_feedback else ""

    prompt = f"""You are a diagram expert. Create a Mermaid architecture diagram based on this analysis.

Project: {project_path}
Focus: {focus if focus else "general"}

Analysis:
{analysis[:2000]}
{revision_note}

Output ONLY a valid Mermaid diagram block. Use flowchart TD or graph LR.
Example format:
```mermaid
graph LR
    A[Module A] --> B[Module B]
    B --> C[(Database)]
```

Generate the diagram now:"""

    result = _call_llm(prompt)

    # Extract mermaid block if present
    match = re.search(r"```mermaid\s*(.*?)```", result, re.DOTALL)
    if match:
        return f"```mermaid\n{match.group(1).strip()}\n```"
    return result


def draw_sequence(description: str, actors: str = "") -> str:
    """Generate a Mermaid sequence diagram."""
    prompt = f"""Create a Mermaid sequence diagram for:

{description}

Actors/participants: {actors if actors else "infer from description"}

Output ONLY the mermaid block:
```mermaid
sequenceDiagram
    ...
```"""
    result = _call_llm(prompt)
    match = re.search(r"```mermaid\s*(.*?)```", result, re.DOTALL)
    if match:
        return f"```mermaid\n{match.group(1).strip()}\n```"
    return result


def draw_flowchart(description: str) -> str:
    """Generate a Mermaid flowchart."""
    prompt = f"""Create a Mermaid flowchart for:

{description}

Output ONLY the mermaid block:
```mermaid
flowchart TD
    ...
```"""
    result = _call_llm(prompt)
    match = re.search(r"```mermaid\s*(.*?)```", result, re.DOTALL)
    if match:
        return f"```mermaid\n{match.group(1).strip()}\n```"
    return result
