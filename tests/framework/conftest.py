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


@pytest.fixture
def filesystem_calls(monkeypatch):
    """Replace file system lookups with recorders that fail; yields the call log.

    Used to prove that network (UNC) paths are rejected before any lookup that
    could contact a remote host. No real network access happens in these tests.
    """
    import importlib

    calls: list[tuple[str, tuple]] = []

    def recorder(name: str):
        def record(*args, **_kwargs):
            calls.append((name, args))
            raise OSError(f"unexpected file system access: {name}")

        return record

    with monkeypatch.context() as patch:
        for module_name, attribute in FILESYSTEM_FUNCTIONS:
            module = importlib.import_module(module_name.replace("os.path", os.path.__name__))
            patch.setattr(module, attribute, recorder(f"{module_name}.{attribute}"))
        yield calls
