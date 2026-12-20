"""Helpers for testing the Claude Code hooks in `.claude/hooks/`.

Commands in these tests are only text inside JSON: no tested command is executed.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOOKS_DIR = ROOT / ".claude" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))


@dataclass
class HookRun:
    returncode: int
    stdout: str
    stderr: str
    seconds: float


def run_hook(
    script: str,
    payload: dict | str | bytes,
    env: dict[str, str] | None = None,
    argv: list[str] | None = None,
) -> HookRun:
    """Run a hook script as a subprocess, feeding `payload` on stdin."""
    if isinstance(payload, dict):
        data = json.dumps(payload).encode("utf-8")
    elif isinstance(payload, str):
        data = payload.encode("utf-8")
    else:
        data = payload
    command = argv or [sys.executable, "-I", str(HOOKS_DIR / script)]
    start = time.perf_counter()
    result = subprocess.run(  # noqa: S603 - fixed argument list, no shell
        command, input=data, capture_output=True, env=env, timeout=30, check=False
    )
    return HookRun(
        result.returncode,
        result.stdout.decode("utf-8", "replace"),
        result.stderr.decode("utf-8", "replace"),
        time.perf_counter() - start,
    )


def event(tool_name: str, tool_input: dict, cwd: str | None = None) -> dict:
    """A PreToolUse/PostToolUse payload in the documented shape."""
    payload = {
        "session_id": "test-session",
        "transcript_path": "transcript.jsonl",
        "cwd": cwd or str(ROOT),
        "permission_mode": "default",
        "hook_event_name": "PreToolUse",
        "tool_name": tool_name,
        "tool_input": tool_input,
        "tool_use_id": "toolu_test",
    }
    return payload


MALFORMED_INPUTS: list[bytes] = [
    b"",
    b"   \n",
    b"not json",
    b"[]",
    b'"string"',
    b'{"tool_name": "Bash"}',
    b'{"tool_input": {"command": "ls"}}',
    b'{"tool_name": 7, "tool_input": {}}',
    b'{"tool_name": "Bash", "tool_input": "ls"}',
    b'{"tool_name": "Bash", "tool_input": {}}',
    b'{"tool_name": "Bash", "tool_input": {"command": 123}}',
    b'{"tool_name": "Bash", "tool_input": {"command": ""}}',
    b'{"tool_name": "Read", "tool_input": {}}',
    b'{"tool_name": "Read", "tool_input": {"file_path": null}}',
    b"\xff\xfe\x00 invalid utf-8",
    b'{"tool_name": "Bash", "tool_input": {"command": "' + b"a" * 1_000_100 + b'"}}',
]


def is_event_for_other_tool(payload: bytes, tools: set[str]) -> bool:
    """True if `payload` is a well-formed event for a tool the hook does not judge."""
    if len(payload) > 1_000_000:
        return False
    try:
        data = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return False
    return (
        isinstance(data, dict)
        and isinstance(data.get("tool_name"), str)
        and isinstance(data.get("tool_input"), dict)
        and data["tool_name"] not in tools
    )


@pytest.fixture
def symlink_or_skip():
    def make(link: Path, target: Path, *, directory: bool = False) -> None:
        try:
            link.symlink_to(target, target_is_directory=directory)
        except (OSError, NotImplementedError) as exc:
            pytest.skip(f"symbolic links not available: {exc}")

    return make


FILESYSTEM_FUNCTIONS = (
    ("os.path", "lexists"),
    ("os.path", "exists"),
    ("os.path", "isfile"),
    ("os.path", "isdir"),
    ("os.path", "islink"),
    ("os.path", "realpath"),
    ("os", "stat"),
    ("os", "lstat"),
    ("os", "scandir"),
    ("os", "listdir"),
)


def call_without_filesystem(func, *args):
    """Call `func(*args)` with every file system lookup replaced by a failing recorder.

    The recorders are installed only for the duration of this one call and restored
    before the caller (or pytest) does anything else, so every recorded call was made
    by the code under test. Returns (result, exception, calls). Used to prove that
    network (UNC) paths are rejected before any lookup that could contact a remote
    host; no real network access happens in these tests.
    """
    calls: list[tuple[str, tuple]] = []

    def recorder(name: str):
        def record(*call_args, **_kwargs):
            calls.append((name, call_args))
            raise OSError(f"unexpected file system access: {name}")

        return record

    saved = []
    for module_name, attribute in FILESYSTEM_FUNCTIONS:
        module = os.path if module_name == "os.path" else os
        saved.append((module, attribute, getattr(module, attribute)))
    try:
        for module, attribute, _original in saved:
            module_name = "os.path" if module is os.path else "os"
            setattr(module, attribute, recorder(f"{module_name}.{attribute}"))
        try:
            result, error = func(*args), None
        except Exception as exc:
            result, error = None, exc
    finally:
        for module, attribute, original in saved:
            setattr(module, attribute, original)
    return result, error, calls
