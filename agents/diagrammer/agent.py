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
    revision_note = f"\n\n上一版被打回，反馈：{revision_feedback}\n请根据反馈修正。" if revision_feedback else ""

    prompt = f"""你是一位图表专家。根据以下架构分析生成 Mermaid 架构图。

项目：{project_path}
关注：{focus if focus else "整体"}

分析：
{analysis[:2000]}
{revision_note}

只输出 Mermaid 代码块，不要其他内容。使用 flowchart TD 或 graph LR。
```mermaid
graph LR
    A[模块A] --> B[模块B]
```

现在生成："""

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
