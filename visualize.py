# visualize.py

def generate_html_report(execution_log: list, requirement: str) -> str:
    """Generate a self-contained HTML report with Mermaid graph + execution log."""
    mermaid = _build_mermaid(execution_log)
    log_html = _build_log_panels(execution_log)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Agent Execution Report</title>
<script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
<style>
  body {{ font-family: system-ui, sans-serif; max-width: 1200px; margin: 0 auto; padding: 2rem; background: #f8f9fa; }}
  h1 {{ color: #1a1a2e; }}
  .requirement {{ background: #e8f4fd; border-left: 4px solid #3498db; padding: 1rem; margin-bottom: 2rem; border-radius: 4px; }}
  .graph-container {{ background: white; padding: 2rem; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); margin-bottom: 2rem; }}
  .log-container {{ background: white; padding: 2rem; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
  details {{ margin-bottom: 1rem; border: 1px solid #e0e0e0; border-radius: 6px; overflow: hidden; }}
  summary {{ padding: 0.75rem 1rem; cursor: pointer; font-weight: 600; background: #f5f5f5; }}
  summary:hover {{ background: #eee; }}
  .node-done summary {{ border-left: 4px solid #27ae60; }}
  .node-passed summary {{ border-left: 4px solid #27ae60; }}
  .node-failed summary {{ border-left: 4px solid #e74c3c; }}
  .node-timeout summary {{ border-left: 4px solid #f39c12; }}
  .detail-body {{ padding: 1rem; }}
  .label {{ font-weight: 600; color: #555; font-size: 0.85rem; text-transform: uppercase; margin-top: 0.5rem; }}
  pre {{ background: #f4f4f4; padding: 0.75rem; border-radius: 4px; overflow-x: auto; font-size: 0.85rem; white-space: pre-wrap; }}
  .badge {{ display: inline-block; padding: 0.2rem 0.6rem; border-radius: 12px; font-size: 0.75rem; font-weight: 600; }}
  .badge-done, .badge-passed {{ background: #d5f5e3; color: #1e8449; }}
  .badge-failed {{ background: #fde8e8; color: #c0392b; }}
  .badge-timeout {{ background: #fef9e7; color: #d68910; }}
</style>
</head>
<body>
<h1>Agent Execution Report</h1>
<div class="requirement"><strong>Requirement:</strong> {_escape(requirement)}</div>

<div class="graph-container">
  <h2>Agent Graph</h2>
  <div class="mermaid">{mermaid}</div>
</div>

<div class="log-container">
  <h2>Execution Log</h2>
  {log_html}
</div>

<script>mermaid.initialize({{ startOnLoad: true, theme: 'default' }});</script>
</body>
</html>"""


def _build_mermaid(log: list) -> str:
    status_map = {}
    for e in log:
        status_map[e["node"]] = e["status"]

    def color(node):
        s = status_map.get(node, "pending")
        if s in ("done", "passed"):
            return "fill:#d5f5e3,stroke:#27ae60"
        if s == "failed":
            return "fill:#fde8e8,stroke:#e74c3c"
        return "fill:#f5f5f5,stroke:#999"

    lines = [
        "flowchart TD",
        "    A([START]) --> B[plan_node]",
        "    B --> C[code_node]",
        "    C --> D[start_service_node]",
        "    D --> E[test_node]",
        "    E --> F[stop_service_node]",
        "    F --> G{routing}",
        "    G -->|pass| H[doc_node]",
        "    G -->|pass| I[visualize_node]",
        "    G -->|fail & retry| C",
        "    G -->|fail & max retries| Z([END])",
        "    H --> J[merge_node]",
        "    I --> J",
        "    J --> Z",
    ]
    node_map = {
        "plan": "B", "code": "C", "start_service": "D", "test": "E",
        "stop_service": "F", "doc": "H", "visualize": "I"
    }
    for node, var in node_map.items():
        lines.append(f"    style {var} {color(node)}")
    return "\n".join(lines)


def _build_log_panels(log: list) -> str:
    panels = []
    for i, entry in enumerate(log):
        node = entry["node"]
        status = entry["status"]
        duration = entry.get("duration_ms", 0)
        inp = entry.get("input", "")
        out = entry.get("output", "")
        panels.append(f"""
<details class="node-{status}">
  <summary>
    #{i+1} {node}
    <span class="badge badge-{status}">{status}</span>
    <span style="color:#999;font-weight:400;margin-left:1rem">{duration}ms</span>
  </summary>
  <div class="detail-body">
    <div class="label">Input</div>
    <pre>{_escape(str(inp))}</pre>
    <div class="label">Output</div>
    <pre>{_escape(str(out))}</pre>
  </div>
</details>""")
    return "\n".join(panels)


def _escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
