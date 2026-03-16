# scripts/draw_graph.py
"""Render the LangGraph structure as PNG or print Mermaid source."""
import sys
import subprocess
from pathlib import Path

# Add parent to path so we can import graph
sys.path.insert(0, str(Path(__file__).parent.parent))

from graph import build_graph


def main():
    graph = build_graph()
    output_path = Path("output/graph_structure.png")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        png = graph.get_graph().draw_mermaid_png()
        output_path.write_bytes(png)
        print(f"Graph saved to {output_path}")
        subprocess.run(["open", str(output_path)])
    except Exception as e:
        print(f"Could not render PNG ({e}). Mermaid source:")
        print(graph.get_graph().draw_mermaid())


if __name__ == "__main__":
    main()
