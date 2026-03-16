# agents/code_reader/agent.py
"""CodeReader: real filesystem operations — no LLM needed."""
import os
import subprocess
from pathlib import Path


def read_project_structure(path: str, max_depth: int = 3) -> str:
    """Return directory tree as string."""
    root = Path(path)
    if not root.exists():
        return f"Path not found: {path}"
    lines = []
    def walk(p: Path, depth: int, prefix: str = ""):
        if depth > max_depth:
            return
        try:
            entries = sorted(p.iterdir(), key=lambda x: (x.is_file(), x.name))
        except PermissionError:
            return
        for i, entry in enumerate(entries):
            if entry.name.startswith('.') or entry.name in ('__pycache__', 'node_modules', '.git', 'venv', '.venv'):
                continue
            connector = "└── " if i == len(entries) - 1 else "├── "
            lines.append(f"{prefix}{connector}{entry.name}")
            if entry.is_dir():
                extension = "    " if i == len(entries) - 1 else "│   "
                walk(entry, depth + 1, prefix + extension)
    lines.append(str(root))
    walk(root, 1)
    return "\n".join(lines)


def read_file(path: str, max_lines: int = 200) -> str:
    """Read file contents, truncated to max_lines."""
    p = Path(path)
    if not p.exists():
        return f"File not found: {path}"
    if not p.is_file():
        return f"Not a file: {path}"
    try:
        lines = p.read_text(errors='replace').splitlines()
        result = "\n".join(lines[:max_lines])
        if len(lines) > max_lines:
            result += f"\n... ({len(lines) - max_lines} more lines)"
        return result
    except Exception as e:
        return f"Error reading {path}: {e}"


def search_code(path: str, pattern: str, file_glob: str = "*.py") -> str:
    """Search for pattern in files under path."""
    root = Path(path)
    if not root.exists():
        return f"Path not found: {path}"
    results = []
    for fpath in root.rglob(file_glob):
        if any(skip in str(fpath) for skip in ('__pycache__', '.git', 'venv', '.venv')):
            continue
        try:
            for i, line in enumerate(fpath.read_text(errors='replace').splitlines(), 1):
                if pattern.lower() in line.lower():
                    results.append(f"{fpath}:{i}: {line.rstrip()}")
        except Exception:
            continue
    if not results:
        return f"No matches for '{pattern}' in {path}"
    return "\n".join(results[:100])


def trace_call_chain(path: str, function_name: str) -> str:
    """Find function definition and its callers."""
    root = Path(path)
    if not root.exists():
        return f"Path not found: {path}"
    definitions = []
    callers = []
    for fpath in root.rglob("*.py"):
        if any(skip in str(fpath) for skip in ('__pycache__', '.git', 'venv', '.venv')):
            continue
        try:
            for i, line in enumerate(fpath.read_text(errors='replace').splitlines(), 1):
                if f"def {function_name}" in line:
                    definitions.append(f"DEF {fpath}:{i}: {line.strip()}")
                elif function_name in line and f"def {function_name}" not in line:
                    callers.append(f"CALL {fpath}:{i}: {line.strip()}")
        except Exception:
            continue
    output = definitions + callers[:50]
    return "\n".join(output) if output else f"Function '{function_name}' not found in {path}"
