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
            r = httpx.get(f"{url}/.well-known/agent.json", timeout=1.0)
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

            with st.spinner("Agents working..."):
                from orchestrator.coordinator import handle_user_request
                try:
                    result = asyncio.run(handle_user_request(prompt, progress_callback=progress))
                except Exception as e:
                    result = f"❌ Error: {e}\n\nMake sure all agents are running: `python start_all.py`"

            log_container.empty()
            st.markdown(result)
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
