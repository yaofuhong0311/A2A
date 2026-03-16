# tests/test_code_reader_agent.py
import os
from pathlib import Path
from agents.code_reader.agent import (
    read_project_structure, read_file, search_code, trace_call_chain
)

def test_read_project_structure_returns_tree(tmp_path):
    (tmp_path / "foo.py").write_text("x = 1")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "bar.py").write_text("y = 2")
    result = read_project_structure(str(tmp_path))
    assert "foo.py" in result
    assert "sub" in result

def test_read_file_returns_content(tmp_path):
    f = tmp_path / "hello.py"
    f.write_text("print('hello')")
    result = read_file(str(f))
    assert "print('hello')" in result

def test_read_file_missing():
    result = read_file("/nonexistent/path.py")
    assert "not found" in result.lower() or "error" in result.lower()

def test_search_code_finds_pattern(tmp_path):
    (tmp_path / "main.py").write_text("def hello_world():\n    pass\n")
    result = search_code(str(tmp_path), "hello_world")
    assert "hello_world" in result

def test_search_code_no_match(tmp_path):
    (tmp_path / "main.py").write_text("x = 1\n")
    result = search_code(str(tmp_path), "zzz_not_found")
    assert "No matches" in result

def test_trace_call_chain_finds_function(tmp_path):
    (tmp_path / "main.py").write_text(
        "def my_func():\n    pass\n\nresult = my_func()\n"
    )
    result = trace_call_chain(str(tmp_path), "my_func")
    assert "DEF" in result
    assert "CALL" in result
