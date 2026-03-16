# app.py
import os
import streamlit as st
from dotenv import load_dotenv
import anthropic

load_dotenv()

from agents.route_agent import classify
from graph import build_graph

# ── Page config ──────────────────────────────────────────────
st.set_page_config(page_title="Multi-Agent Chat", page_icon="🤖", layout="centered")
st.title("🤖 Multi-Agent Chat")

# ── Anthropic client for direct streaming ────────────────────
client = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY"),
    base_url=os.getenv("ANTHROPIC_BASE_URL"),
)

# ── Session state ─────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []

# ── Render chat history ───────────────────────────────────────
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ── Chat input ────────────────────────────────────────────────
if prompt := st.chat_input("Ask anything or describe a coding task..."):
    # Show user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Route the message
    intent = classify(prompt)

    with st.chat_message("assistant"):
        if intent == "chat":
            # ── Direct streaming chat ────────────────────────
            def stream_response():
                with client.messages.stream(
                    model="claude-sonnet-4-6",
                    max_tokens=2048,
                    messages=[
                        {"role": m["role"], "content": m["content"]}
                        for m in st.session_state.messages
                    ],
                ) as stream:
                    for text in stream.text_stream:
                        yield text

            full_response = st.write_stream(stream_response())
            st.session_state.messages.append(
                {"role": "assistant", "content": full_response}
            )

        else:
            # ── Multi-agent pipeline with progress ───────────
            graph = build_graph()
            initial_state = {
                "requirement": prompt,
                "plan": "",
                "code": "",
                "test_result": "",
                "test_passed": False,
                "retry_count": 0,
                "max_retries": 3,
                "error_message": "",
                "docs": "",
                "execution_log": [],
                "service_process": None,
            }

            NODE_LABELS = {
                "plan_node": "📋 Analyzing requirement",
                "code_node": "💻 Writing code",
                "start_service_node": "🚀 Starting service",
                "test_node": "🧪 Running tests",
                "stop_service_node": "🛑 Stopping service",
                "fan_out_node": "⚡ Finalizing",
                "doc_node": "📝 Writing documentation",
                "visualize_node": "📊 Generating report",
                "merge_node": "✅ Wrapping up",
            }

            completed_nodes = []
            final_state = initial_state

            with st.status("🤖 Running agent pipeline...", expanded=True) as status:
                for event in graph.stream(initial_state, stream_mode="updates"):
                    for node_name, state_update in event.items():
                        label = NODE_LABELS.get(node_name, node_name)
                        completed_nodes.append(label)
                        st.write(f"✅ {label}")
                        # Merge state updates to track final result
                        if isinstance(state_update, dict):
                            final_state = {**final_state, **state_update}

                if final_state.get("test_passed"):
                    status.update(label="✅ Pipeline complete!", state="complete")
                else:
                    status.update(label="❌ Pipeline failed", state="error")

            # Summary message
            if final_state.get("test_passed"):
                summary = (
                    "✅ **Done! Tests passed.**\n\n"
                    "- 📁 `output/solution/` — generated code\n"
                    "- 📄 `output/docs/README.md` — documentation\n"
                    "- 📊 `output/report.html` — execution report"
                )
            else:
                retries = final_state.get("retry_count", 0)
                summary = (
                    f"❌ **Failed after {retries} retries.**\n\n"
                    "Check `output/report.html` for details."
                )

            st.markdown(summary)
            st.session_state.messages.append({"role": "assistant", "content": summary})
