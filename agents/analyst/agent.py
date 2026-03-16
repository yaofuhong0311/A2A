# agents/analyst/agent.py
"""Analyst Agent — Architecture analysis with CodeReader and Diagrammer collaboration."""
import os
import json
import anthropic
from dotenv import load_dotenv
from common.config import LLM_MODEL, CODE_READER_URL, DIAGRAMMER_URL
from common.a2a_utils import call_agent_skill, call_agent

load_dotenv()

llm = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY"),
    base_url=os.getenv("ANTHROPIC_BASE_URL"),
)


async def analyze_architecture(project_path: str, focus: str = "") -> str:
    """
    Full pipeline: read code → analyze → draw diagram → confirm → return report.
    """
    # Step 1: Get project structure from CodeReader
    structure = await call_agent_skill(CODE_READER_URL, "read_project_structure", path=project_path)

    # Step 2: Read key files if focus is specified
    additional_context = ""
    if focus:
        search_results = await call_agent_skill(
            CODE_READER_URL, "search_code",
            path=project_path, pattern=focus
        )
        additional_context = f"\n\nSearch results for '{focus}':\n{search_results[:3000]}"

    # Step 3: LLM analysis
    analysis_prompt = f"""你是一位软件架构师，请用**中文**写一份架构分析报告。

重要：你没有任何工具，不要输出 XML、函数调用或代码块。
仅根据下面提供的信息，用 Markdown 纯文本写分析。

项目路径：{project_path}
关注领域：{focus if focus else "整体架构"}

项目目录结构：
{structure}
{additional_context}

请涵盖以下内容：
1. 架构概述（2-3段）
2. 核心模块及其职责
3. 组件间的数据流
4. 使用的技术模式"""

    analysis_resp = llm.messages.create(
        model=LLM_MODEL,
        max_tokens=2048,
        messages=[{"role": "user", "content": analysis_prompt}]
    )
    analysis = analysis_resp.content[0].text

    # Step 4: Request diagram from Diagrammer
    diagram_request = json.dumps({
        "skill": "draw_architecture",
        "params": {
            "analysis": analysis,
            "project_path": project_path,
            "focus": focus,
        }
    })
    diagram = await call_agent(DIAGRAMMER_URL, diagram_request)

    # Step 5: Simple confirmation — just check if diagram looks valid, skip if empty
    if not diagram or len(diagram.strip()) < 20:
        diagram = "（图表生成失败，请重试）"
        confirmation = "图表为空"
    else:
        confirm_prompt = f"""根据以下架构分析，判断这个 Mermaid 图表是否准确反映了架构。
请用中文回复，只回复以下两种格式之一：
- "确认：<简短说明>" — 如果图表准确
- "修改：<具体需要修改的内容>" — 如果有明显错误

架构分析摘要：
{analysis[:800]}

Mermaid 图表：
{diagram[:500]}"""

        confirm_resp = llm.messages.create(
            model=LLM_MODEL,
            max_tokens=150,
            messages=[{"role": "user", "content": confirm_prompt}]
        )
        confirmation = confirm_resp.content[0].text

        if confirmation.strip().startswith("修改"):
            revision_request = json.dumps({
                "skill": "draw_architecture",
                "params": {
                    "analysis": analysis,
                    "project_path": project_path,
                    "focus": focus,
                    "revision_feedback": confirmation,
                }
            })
            diagram = await call_agent(DIAGRAMMER_URL, revision_request)

    # Return combined report
    return f"""# 架构报告：{project_path}
{('关注：' + focus) if focus else ''}

## 分析

{analysis}

## 架构图

{diagram}

---
*由 Analyst Agent 生成 | 图表状态：{confirmation[:80]}*
"""


async def analyze_module(project_path: str, module_name: str) -> str:
    """Analyze a specific module by reading its files."""
    # Read module files
    file_content = await call_agent_skill(
        CODE_READER_URL, "search_code",
        path=project_path, pattern=f"class.*{module_name}|def.*{module_name}"
    )

    # LLM analysis
    resp = llm.messages.create(
        model=LLM_MODEL,
        max_tokens=1024,
        messages=[{"role": "user", "content": f"Analyze this module code:\n{file_content[:3000]}\n\nModule: {module_name}\nProvide: purpose, key functions, dependencies."}]
    )
    return resp.content[0].text
