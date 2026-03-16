# app.py
"""Streamlit UI for A2A Agent Marketplace — Code Understanding Assistant."""
import asyncio
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="A2A Agent Marketplace",
    page_icon="🤖",
    layout="wide",
)

st.title("🤖 A2A Agent Marketplace")
st.caption("Multi-agent code understanding powered by A2A protocol")

# ── Sidebar: Agent status ─────────────────────────────────────
with st.sidebar:
    st.header("Agent Status")
    st.info("Start agents with:\n```\npython start_all.py\n```")

    import httpx
    from common.config import (
        REGISTRY_URL, CODE_READER_URL, ANALYST_URL, DIAGRAMMER_URL
    )
    AGENT_URLS = {
        "Registry": REGISTRY_URL,
        "CodeReader": CODE_READER_URL,
        "Analyst": ANALYST_URL,
        "Diagrammer": DIAGRAMMER_URL,
    }
    for name, url in AGENT_URLS.items():
        try:
            r = httpx.get(f"{url}/.well-known/agent-card.json", timeout=1.0)
            st.success(f"✅ {name}")
        except Exception:
            st.error(f"❌ {name} (offline)")

    st.divider()
    st.subheader("Example requests")
    examples = [
        "帮我分析 /Users/yaofuhong/coding/cip_backend 的支付模块架构",
        "分析 /Users/yaofuhong/coding/agent2agent 的整体架构",
        "读取 /Users/yaofuhong/coding/agent2agent 的目录结构",
    ]
    for ex in examples:
        if st.button(ex[:40] + "...", key=ex):
            st.session_state["prefill"] = ex

# ── Main chat area ────────────────────────────────────────────
col1, col2 = st.columns([3, 2])

with col1:
    st.subheader("Chat")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Render history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Input (with prefill support from sidebar buttons)
    prefill = st.session_state.pop("prefill", "")
    prompt = st.chat_input("描述你想分析的项目或模块...", key="chat_input")
    if not prompt and prefill:
        prompt = prefill

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            # Show A2A communication log in real-time
            log_container = st.empty()
            log_lines = []

            def progress(step: str):
                log_lines.append(step)
                log_container.markdown("\n".join(log_lines))

            with st.spinner("Agents working... (may take 1-2 minutes for full analysis)"):
                from orchestrator.coordinator import handle_user_request
                try:
                    result = asyncio.run(asyncio.wait_for(
                        handle_user_request(prompt, progress_callback=progress),
                        timeout=300.0
                    ))
                except Exception as e:
                    result = f"❌ Error: {e}\n\nMake sure all agents are running: `python start_all.py`"

            log_container.empty()
            st.markdown(result)

            # ── 渲染 Mermaid 图表 + 生成可分享 HTML ──────────
            import re
            mermaid_match = re.search(r"```mermaid\s*(.*?)```", result, re.DOTALL)
            if mermaid_match:
                mermaid_code = mermaid_match.group(1).strip()

                # 在 Streamlit 里直接渲染
                st.subheader("架构图预览")
                html_embed = f"""
<div id="mermaid-diagram" style="background:white;padding:20px;border-radius:8px;">
  <pre class="mermaid">{mermaid_code}</pre>
</div>
<script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
<script>mermaid.initialize({{startOnLoad:true, theme:'default'}});</script>
"""
                st.components.v1.html(html_embed, height=500, scrolling=True)

                # 生成可分享的独立 HTML 文件
                import pathlib, html as html_lib
                report_title = prompt[:50]
                standalone_html = f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<title>架构图 - {html_lib.escape(report_title)}</title>
<script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
<style>
  body{{font-family:system-ui,sans-serif;max-width:1200px;margin:0 auto;padding:2rem;background:#f8f9fa}}
  h1{{color:#1a1a2e}}
  .diagram{{background:white;padding:2rem;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,.1);margin:1rem 0}}
  .report{{background:white;padding:2rem;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,.1);white-space:pre-wrap;font-size:.9rem}}
</style>
</head>
<body>
<h1>架构报告</h1>
<p style="color:#666">{html_lib.escape(prompt)}</p>
<div class="diagram">
  <h2>架构图</h2>
  <div class="mermaid">{html_lib.escape(mermaid_code)}</div>
</div>
<div class="report">
  <h2>分析报告</h2>
  {html_lib.escape(result)}
</div>
<script>mermaid.initialize({{startOnLoad:true,theme:'default'}});</script>
</body>
</html>"""
                output_path = pathlib.Path("output/report.html")
                output_path.parent.mkdir(exist_ok=True)
                output_path.write_text(standalone_html, encoding="utf-8")

                st.download_button(
                    label="📥 下载 HTML 报告",
                    data=standalone_html,
                    file_name="architecture_report.html",
                    mime="text/html",
                )
                st.caption(f"已保存到 `output/report.html`")

            st.session_state.messages.append({"role": "assistant", "content": result})

with col2:
    st.subheader("A2A Communication Log")
    st.info(
        "When you submit a request, you'll see the agent-to-agent "
        "communication here:\n\n"
        "1. Orchestrator → Registry (discover agents)\n"
        "2. Analyst → CodeReader (read structure)\n"
        "3. Analyst → CodeReader (read files)\n"
        "4. Analyst → Diagrammer (generate diagram)\n"
        "5. Analyst → Diagrammer (confirm/revise)\n"
    )
    st.divider()
    if st.session_state.get("messages"):
        last_user = next(
            (m["content"] for m in reversed(st.session_state.messages) if m["role"] == "user"),
            None
        )
        if last_user:
            from orchestrator.router import route_request
            try:
                route = asyncio.run(route_request(last_user))
                st.json(route)
            except Exception:
                pass
