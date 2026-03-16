# Streamlit Chat UI Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Streamlit chat interface that routes user messages to either direct Claude streaming (simple Q&A) or the multi-agent LangGraph pipeline (coding tasks) with real-time progress.

**Architecture:** `app.py` calls `route_agent.classify()` to detect intent, then either streams Claude directly via `client.messages.stream()` or runs `graph.stream()` showing per-node progress in `st.status()`. All existing `agents/` code is reused unchanged.

**Tech Stack:** Streamlit >= 1.35, existing LangGraph agents, Anthropic SDK streaming, python-dotenv

---

## Task 1: Add Streamlit Dependency

**Files:**
- Modify: `requirements.txt`

**Step 1: Add streamlit to requirements.txt**

Add this line to `/Users/yaofuhong/coding/agent2agent/requirements.txt`:
```
streamlit>=1.35.0
```

**Step 2: Install**

Run: `pip install streamlit`
Expected: Installed successfully

**Step 3: Commit**

```bash
git add requirements.txt
git commit -m "chore: add streamlit dependency"
```

---

## Task 2: Route Agent

**Files:**
- Create: `agents/route_agent.py`
- Create: `tests/test_route_agent.py`

**Step 1: Write the failing test**

```python
# tests/test_route_agent.py
from unittest.mock import patch, MagicMock
from agents.route_agent import classify

def test_classify_returns_chat_for_simple_query():
    mock_response = MagicMock()
    mock_response.content[0].text = "chat"
    with patch("agents.route_agent.client.messages.create", return_value=mock_response):
        result = classify("帮我翻译：Hello World")
    assert result == "chat"

def test_classify_returns_code_for_coding_task():
    mock_response = MagicMock()
    mock_response.content[0].text = "code"
    with patch("agents.route_agent.client.messages.create", return_value=mock_response):
        result = classify("写一个 FastAPI 的 /hello 接口")
    assert result == "code"

def test_classify_defaults_to_chat_on_unexpected_output():
    mock_response = MagicMock()
    mock_response.content[0].text = "  CODE  \n"  # messy output
    with patch("agents.route_agent.client.messages.create", return_value=mock_response):
        result = classify("写一个接口")
    assert result == "code"

def test_classify_defaults_to_chat_on_unknown():
    mock_response = MagicMock()
    mock_response.content[0].text = "unknown_gibberish"
    with patch("agents.route_agent.client.messages.create", return_value=mock_response):
        result = classify("something")
    assert result == "chat"
```

**Step 2: Run to verify it fails**

Run: `python -m pytest tests/test_route_agent.py -v`
Expected: FAIL with `ModuleNotFoundError`

**Step 3: Write implementation**

```python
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
```

**Step 4: Run tests to verify pass**

Run: `python -m pytest tests/test_route_agent.py -v`
Expected: 4 tests PASS

**Step 5: Commit**

```bash
git add agents/route_agent.py tests/test_route_agent.py
git commit -m "feat: add route_agent for intent classification"
```

---

## Task 3: Streamlit App

**Files:**
- Create: `app.py`

No unit tests for the Streamlit app itself — test manually by running it.

**Step 1: Write app.py**

```python
# app.py
import os
import sys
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
                "plan_node": "Analyzing requirement...",
                "code_node": "Writing code...",
                "start_service_node": "Starting service...",
                "test_node": "Running tests...",
                "stop_service_node": "Stopping service...",
                "fan_out_node": "Finalizing...",
                "doc_node": "Writing documentation...",
                "visualize_node": "Generating report...",
                "merge_node": "Wrapping up...",
            }

            status_items = {}
            final_state = None

            with st.status("Running agent pipeline...", expanded=True) as status:
                for event in graph.stream(initial_state, stream_mode="updates"):
                    for node_name, state_update in event.items():
                        label = NODE_LABELS.get(node_name, node_name)
                        # Mark previous as done
                        for k, v in status_items.items():
                            if v == "running":
                                status_items[k] = "done"
                        status_items[node_name] = "running"

                        # Render progress
                        for n, s in status_items.items():
                            lbl = NODE_LABELS.get(n, n)
                            if s == "done":
                                st.write(f"✅ {lbl}")
                            else:
                                st.write(f"🔄 {lbl}")

                        final_state = state_update

                # Mark all done
                for node_name in status_items:
                    status_items[node_name] = "done"

                if final_state and final_state.get("test_passed"):
                    status.update(label="✅ Done!", state="complete")
                else:
                    status.update(label="❌ Failed", state="error")

            # Build summary message
            if final_state and final_state.get("test_passed"):
                summary = "✅ **Done!** Code generated and tests passed.\n\n"
                summary += "📁 `output/solution/` — generated code\n"
                summary += "📄 `output/docs/README.md` — documentation\n"
                summary += "📊 `output/report.html` — execution report"
            else:
                retries = (final_state or {}).get("retry_count", 0)
                summary = f"❌ **Failed** after {retries} retries. Check `output/report.html` for details."

            st.markdown(summary)
            st.session_state.messages.append({"role": "assistant", "content": summary})
```

**Step 2: Run the app**

```bash
cd /Users/yaofuhong/coding/agent2agent
streamlit run app.py
```

Expected: Browser opens at http://localhost:8501 with chat interface.

**Step 3: Manual test — simple chat**

Type: `翻译成英文：你好世界`
Expected: Streams a direct translation response (no agent pipeline)

**Step 4: Manual test — coding task**

Type: `Build a FastAPI service with a GET /hello endpoint`
Expected: Shows `st.status()` with each node step, then success message

**Step 5: Commit**

```bash
git add app.py
git commit -m "feat: add streamlit chat UI with agent routing"
```

---

## Final Verification

Run all unit tests (should still be 18 passing):
```bash
python -m pytest tests/ -v
```

Run the app:
```bash
streamlit run app.py
```
