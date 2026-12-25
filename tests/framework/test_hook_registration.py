"""Tests for hook registration in `.claude/settings.json` (M4).

Includes the real registered invocation (exec form through uv), run with harmless
JSON input, to measure execution time and check exit codes end to end.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import pytest
from conftest import HOOKS_DIR, ROOT, event

SETTINGS = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
HOOKS = SETTINGS["hooks"]

# SHA-256 of the canonical JSON of the "permissions" block merged in M3 (PR #5,
# main at 7dccf90). Later milestones may only add the approved rules below; the M3
# rules themselves must stay exactly as merged.
M3_PERMISSIONS_SHA256 = "9fdcab97063656c27c3d5316a915626ab79134b9ad0e04abf44f8d5156f6ed0e"
# M5 (decision D2b): stricter ask rules so acceptEdits mode does not auto-approve rm.
# M9 (Spec 004, Q-3 and P-2): file tools ask before they write an active MCP configuration.
# M10 (plan, D-7, approved by the owner on 2026-12-25): releases are public, so they ask first.
APPROVED_ADDITIONS = {
    "ask": [
        "Bash(rm *)",
        "Bash(rmdir *)",
        "Edit(.mcp.json)",
        "Bash(gh release *)",
        "PowerShell(gh release *)",
    ]
}

INVOCATION_PREFIX = [
    "run",
    "--offline",
    "--no-sync",
    "--no-python-downloads",
    "--project",
    "${CLAUDE_PROJECT_DIR}",
    "python",
    "-I",
]

EXPECTED = {
    ("PreToolUse", "Bash|PowerShell"): ("guard_shell.py", True),
    ("PreToolUse", "Read|Edit|Write|MultiEdit|NotebookEdit|Grep"): ("protect_paths.py", True),
    ("PostToolUse", "Edit|Write|MultiEdit"): ("format_python.py", False),
}

ALLOWED_IMPORTS = {
    "__future__",
    "_hooklib",
    "collections.abc",
    "dataclasses",
    "itertools",
    "json",
    "os",
    "pathlib",
    "re",
    "shlex",
    "sys",
    "typing",
}


def registered() -> dict[tuple[str, str], dict]:
    found = {}
    for event_name, groups in HOOKS.items():
        for group in groups:
            assert len(group["hooks"]) == 1
            found[(event_name, group["matcher"])] = group["hooks"][0]
    return found


def test_m3_permissions_preserved_with_only_approved_additions() -> None:
    permissions = json.loads(json.dumps(SETTINGS["permissions"]))
    for kind, rules in APPROVED_ADDITIONS.items():
        for rule in rules:
            assert permissions[kind].count(rule) == 1, f"approved {kind} rule missing: {rule}"
            permissions[kind].remove(rule)
    canonical = json.dumps(permissions, sort_keys=True, separators=(",", ":"))
    assert hashlib.sha256(canonical.encode()).hexdigest() == M3_PERMISSIONS_SHA256


def test_only_expected_events_and_matchers() -> None:
    assert set(HOOKS) == {"PreToolUse", "PostToolUse"}
    assert set(registered()) == set(EXPECTED)


@pytest.mark.parametrize(("key", "expected"), EXPECTED.items(), ids=lambda v: str(v))
def test_handler_uses_exec_form_offline_invocation(key, expected) -> None:
    script, guard = expected
    handler = registered()[key]
    assert handler["type"] == "command"
    assert handler["command"] == "uv"
    assert handler["args"] == [
        *INVOCATION_PREFIX,
        f"${{CLAUDE_PROJECT_DIR}}/.claude/hooks/{script}",
    ]
    assert "shell" not in handler  # exec form: no shell parses the arguments
    assert (HOOKS_DIR / script).is_file()
    if guard:
        assert handler["onFailure"] == "block"
        assert handler["timeout"] <= 10
    else:
        assert handler.get("onFailure", "continue") == "continue"
        assert handler["timeout"] <= 30


@pytest.mark.parametrize("path", sorted(HOOKS_DIR.glob("*.py")), ids=lambda p: p.name)
def test_hooks_use_no_network_or_install_capable_modules(path: Path) -> None:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
    allowed = ALLOWED_IMPORTS | ({"subprocess"} if path.name == "format_python.py" else set())
    assert imported <= allowed, imported - allowed


def test_formatter_runs_ruff_from_the_current_interpreter_only() -> None:
    source = (HOOKS_DIR / "format_python.py").read_text(encoding="utf-8")
    assert '[sys.executable, "-I", "-m", "ruff", "format"' in source
    for word in ('"uv"', '"pip"', '"install"', "shell=True"):
        assert word not in source


def registered_argv(script_key: tuple[str, str]) -> list[str]:
    handler = registered()[script_key]
    root = str(ROOT)
    return [handler["command"]] + [
        arg.replace("${CLAUDE_PROJECT_DIR}", root) for arg in handler["args"]
    ]


REAL_INVOCATION_CASES = [
    (("PreToolUse", "Bash|PowerShell"), event("Bash", {"command": "git status"}), 0),
    (("PreToolUse", "Bash|PowerShell"), event("Bash", {"command": "git push --force"}), 2),
    (
        ("PreToolUse", "Read|Edit|Write|MultiEdit|NotebookEdit|Grep"),
        event("Read", {"file_path": str(ROOT / "README.md")}),
        0,
    ),
    (
        ("PreToolUse", "Read|Edit|Write|MultiEdit|NotebookEdit|Grep"),
        event("Read", {"file_path": str(ROOT / ".env")}),
        2,
    ),
    (
        ("PostToolUse", "Edit|Write|MultiEdit"),
        event("Edit", {"file_path": str(ROOT / "README.md")}),
        0,
    ),
]


@pytest.mark.skipif(shutil.which("uv") is None, reason="uv is not on PATH")
@pytest.mark.parametrize(("key", "payload", "expected"), REAL_INVOCATION_CASES)
def test_registered_invocation_exit_code_and_time(key, payload, expected) -> None:
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(ROOT)}
    start = time.perf_counter()
    result = subprocess.run(  # noqa: S603 - argument list from the settings file, no shell
        registered_argv(key),
        input=json.dumps(payload).encode(),
        capture_output=True,
        env=env,
        timeout=30,
        check=False,
    )
    elapsed = time.perf_counter() - start
    assert result.returncode == expected, result.stderr.decode(errors="replace")
    assert result.stdout == b""
    assert elapsed < 2.0, f"{elapsed:.2f} s"
