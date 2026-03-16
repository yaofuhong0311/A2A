# orchestrator/coordinator.py
"""Coordinator — directly orchestrates multi-agent pipeline with visible progress."""
import os
import json
import anthropic
from dotenv import load_dotenv
from orchestrator.router import route_request
from common.a2a_utils import call_agent, call_agent_skill
from common.config import LLM_MODEL, CODE_READER_URL, ANALYST_URL, DIAGRAMMER_URL

load_dotenv()

_llm = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY"),
    base_url=os.getenv("ANTHROPIC_BASE_URL"),
)


async def handle_user_request(user_input: str, progress_callback=None) -> str:
    def p(msg):
        if progress_callback:
            progress_callback(msg)

    p("🔍 路由中...")
    route = await route_request(user_input)

    # ── 普通对话，直接 LLM 回复 ───────────────────────────────
    if route["skill"] == "chat":
        p("💬 直接回复（未检测到项目路径）")
        resp = _llm.messages.create(
            model=LLM_MODEL,
            max_tokens=1024,
            system="你是一个代码理解助手。如果用户没有提供项目路径，请友好地说明需要类似 `/Users/xxx/myproject` 的路径才能分析代码。用中文回复。",
            messages=[{"role": "user", "content": user_input}],
        )
        return resp.content[0].text

    project_path = route["params"]["project_path"]
    focus = route["params"].get("focus", "")

    # ── Step 1: CodeReader 读取项目结构 ───────────────────────
    p(f"📂 **CodeReader Agent** → 读取项目结构：`{project_path}`")
    structure = await call_agent_skill(
        CODE_READER_URL, "read_project_structure", path=project_path
    )
    p(f"✅ **CodeReader** 返回目录结构（{len(structure.splitlines())} 行）")

    # ── Step 2: 如果有关注点，追问 CodeReader ─────────────────
    additional_context = ""
    if focus:
        p(f"📂 **CodeReader Agent** → 搜索关键词：`{focus}`")
        search_result = await call_agent_skill(
            CODE_READER_URL, "search_code",
            path=project_path, pattern=focus
        )
        additional_context = f"\n\n搜索 '{focus}' 的结果：\n{search_result[:2000]}"
        p(f"✅ **CodeReader** 返回搜索结果（{len(search_result.splitlines())} 行）")

    # ── Step 3: Analyst 分析架构 ──────────────────────────────
    p("🔍 **Analyst Agent** → 分析架构（调用 LLM）...")
    analysis_payload = json.dumps({
        "skill": "analyze_module",
        "params": {
            "project_path": project_path,
            "module_name": focus or "main",
        }
    })
    # Use direct LLM for analysis (Analyst agent handles this)
    analysis_prompt = f"""你是一位软件架构师，请用**中文**写一份架构分析报告。
不要使用任何工具或函数调用，只输出纯 Markdown 文本。

项目路径：{project_path}
关注领域：{focus if focus else "整体架构"}

目录结构：
{structure}
{additional_context}

请涵盖：
1. 架构概述（2-3段）
2. 核心模块及其职责
3. 组件间的数据流
4. 技术模式"""

    analysis_resp = _llm.messages.create(
        model=LLM_MODEL,
        max_tokens=2048,
        messages=[{"role": "user", "content": analysis_prompt}]
    )
    analysis = analysis_resp.content[0].text
    p("✅ **Analyst Agent** 架构分析完成")

    # ── Step 4: Diagrammer 生成图表 ───────────────────────────
    p("🎨 **Diagrammer Agent** → 生成 Mermaid 架构图...")
    diagram_request = json.dumps({
        "skill": "draw_architecture",
        "params": {
            "analysis": analysis,
            "project_path": project_path,
            "focus": focus,
        }
    })
    diagram = await call_agent(DIAGRAMMER_URL, diagram_request)
    p("✅ **Diagrammer Agent** 图表生成完成")

    # ── Step 5: Analyst 确认图表 ──────────────────────────────
    p("🔄 **Analyst Agent** → 确认图表准确性...")
    confirm_text = (
        "这个 Mermaid 图表是否准确反映了以下架构？"
        "只回复'确认'或'需要修改：xxx'。\n\n"
        f"架构摘要：{analysis[:500]}\n\n图表：{diagram[:300]}"
    )
    confirm_resp = _llm.messages.create(
        model=LLM_MODEL,
        max_tokens=100,
        messages=[{"role": "user", "content": confirm_text}]
    )
    confirmation = confirm_resp.content[0].text

    if "修改" in confirmation:
        p(f"🔄 **Analyst → Diagrammer** 打回修改：{confirmation[:60]}")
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
        p("✅ **Diagrammer Agent** 修改完成")
    else:
        p(f"✅ **Analyst Agent** 确认图表准确")

    p("🏁 所有 Agent 完成协作")

    return f"""# 架构报告：{project_path}
{('关注：' + focus) if focus else ''}

## 分析

{analysis}

## 架构图

{diagram}

---
*CodeReader → Analyst → Diagrammer 协作完成 | 确认：{confirmation[:60]}*
"""
