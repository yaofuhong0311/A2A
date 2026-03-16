# Streamlit Chat UI Design

**Date:** 2026-03-16
**Status:** Approved

## Overview

A Streamlit chat interface that routes user messages to either direct Claude streaming (simple Q&A) or the multi-agent LangGraph pipeline (coding tasks), with real-time progress display.

## Architecture

```
User Input
   ↓
route_agent.classify(message) → "chat" | "code"
   ↓
"chat" → client.messages.stream() → st.write_stream()
"code" → graph.stream() → st.status() per node → report.html link
```

## Components

### agents/route_agent.py
- Single LLM call with short prompt
- Returns "chat" or "code"
- Uses claude-haiku-4-5 for speed (cheap + fast)

### app.py (Streamlit)
- `st.chat_input` for user input
- `st.session_state.messages` for chat history
- On "chat": stream tokens directly into chat bubble
- On "code": show `st.status()` expanding with each node completion, then show report link

## UI Flow (code path)
```
st.status("Running agent pipeline...")
  ✅ route_node: coding task detected
  ✅ plan_node (1.2s)
  ✅ code_node (3.4s)
  🔄 start_service_node...
  ✅ start_service_node (8.1s)
  ✅ test_node: 3 passed (2.1s)
  ✅ stop_service_node
  ✅ doc_node + visualize_node (parallel)
"Done! Open report.html"
```

## Tech
- Streamlit >= 1.35 (has st.write_stream)
- LangGraph graph.stream() for node-by-node events
- Existing agents/ code unchanged
