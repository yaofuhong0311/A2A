# A2A Agent Marketplace — Code Understanding Assistant

A multi-agent system built on the [A2A protocol](https://a2a-protocol.org/) where specialized agents collaborate to analyze codebases and generate architecture diagrams.

## Architecture

```
User Request
     ↓
Orchestrator  →  Registry (discover agents)
     ↓
Analyst Agent
  ├─── A2A →  CodeReader (read project structure)
  ├─── A2A →  CodeReader (search for focus area)
  ├─ LLM analysis
  ├─── A2A →  Diagrammer (generate Mermaid diagram)
  └─── A2A →  Diagrammer (confirm/revise diagram)
     ↓
Final Report + Architecture Diagram
```

## Agents

| Agent | Port | Skills |
|-------|------|--------|
| Registry | 5000 | list, find, get |
| CodeReader | 5001 | read_project_structure, read_file, search_code, trace_call_chain |
| Analyst | 5002 | analyze_architecture, analyze_module |
| Diagrammer | 5003 | draw_architecture, draw_sequence, draw_flowchart |

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set up .env
cp .env.example .env  # add ANTHROPIC_API_KEY and ANTHROPIC_BASE_URL

# 3. Start all agents
python start_all.py

# 4. Open UI (in another terminal)
streamlit run app.py
```

## Example Usage

```
帮我分析 /Users/xxx/coding/my_project 的支付模块架构
```

The system will:
1. Read the project directory structure (CodeReader)
2. Search for payment-related code (CodeReader)
3. Generate architecture analysis (Analyst + LLM)
4. Draw Mermaid architecture diagram (Diagrammer + LLM)
5. Confirm/revise diagram (Analyst ↔ Diagrammer)
6. Return full report with embedded diagram

## A2A Protocol

Each agent is an independent A2A server exposing:
- `GET /.well-known/agent.json` — AgentCard (capabilities)
- `POST /` — JSON-RPC task execution

Agents communicate via `A2AClient` using `send_message()`.
