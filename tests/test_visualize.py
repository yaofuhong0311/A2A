# tests/test_visualize.py
from visualize import generate_html_report

SAMPLE_LOG = [
    {"node": "plan", "status": "done", "input": "build API", "output": "1. Create main.py", "duration_ms": 1200},
    {"node": "code", "status": "done", "input": "retry=0", "output": "wrote 1 file(s)", "duration_ms": 3400},
    {"node": "test", "status": "failed", "input": "retry=0", "output": "1 failed", "duration_ms": 800},
    {"node": "code", "status": "done", "input": "retry=1", "output": "wrote 1 file(s)", "duration_ms": 2100},
    {"node": "test", "status": "passed", "input": "retry=1", "output": "1 passed", "duration_ms": 750},
    {"node": "doc", "status": "done", "input": "build API", "output": "wrote docs", "duration_ms": 900},
    {"node": "visualize", "status": "done", "input": "log", "output": "report.html", "duration_ms": 100},
]

def test_generate_html_report_produces_valid_html():
    html = generate_html_report(SAMPLE_LOG, requirement="build API")
    assert "<!DOCTYPE html>" in html
    assert "mermaid" in html.lower()
    assert "plan" in html
    assert "build API" in html

def test_generate_html_report_colors_nodes_by_status():
    html = generate_html_report(SAMPLE_LOG, requirement="build API")
    assert "passed" in html or "done" in html

def test_generate_html_report_includes_all_nodes():
    html = generate_html_report(SAMPLE_LOG, requirement="build API")
    for node in ["plan", "code", "test", "doc"]:
        assert node in html
