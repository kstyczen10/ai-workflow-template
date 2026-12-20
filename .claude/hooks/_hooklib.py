"""Shared helpers for the project's Claude Code hooks.

Standard library only. Hooks never access the network, never install anything and
never return an "allow" decision: they can only add restrictions on top of the
permission rules in `.claude/settings.json`.

Exit codes (Claude Code hooks): 0 = no objection (the normal permission flow
continues), 2 = block (stderr is shown to Claude as the reason).
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO

EXIT_NO_OBJECTION = 0
EXIT_BLOCK = 2
MAX_INPUT_BYTES = 1_000_000

SECRET_SUFFIXES = (".pem", ".key")
SECRET_DIRECTORIES = ("secrets",)
CREDENTIAL_DIRECTORIES = (".ssh", ".aws")
WRITE_PROTECTED_DIRECTORIES = (".git",)


class HookInputError(ValueError):
    """The hook input is missing, malformed or of an unexpected shape."""


def read_event(stream: BinaryIO | None = None) -> dict:
    """Read and validate the JSON event that Claude Code writes to stdin."""
    source = stream if stream is not None else sys.stdin.buffer
    raw = source.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise HookInputError("input too large")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise HookInputError("input is not valid UTF-8") from None
    if not text.strip():
        raise HookInputError("empty input")
    try:
        event = json.loads(text)
    except json.JSONDecodeError as exc:
        raise HookInputError(f"invalid JSON ({exc.msg})") from None
    if not isinstance(event, dict):
        raise HookInputError("input is not a JSON object")
    if not isinstance(event.get("tool_name"), str):
        raise HookInputError("missing or invalid tool_name")
    if not isinstance(event.get("tool_input"), dict):
        raise HookInputError("missing or invalid tool_input")
    return event


def require_string(tool_input: dict, key: str) -> str:
    value = tool_input.get(key)
    if not isinstance(value, str) or not value.strip():
        raise HookInputError(f"missing or invalid tool_input.{key}")
    return value


def run_guard(name: str, check: Callable[[dict], str | None]) -> int:
    """Run a guard and fail closed: any error blocks the tool call."""
    try:
        reason = check(read_event())
    except HookInputError as exc:
        reason = f"invalid hook input: {exc}; failing closed"
    except Exception as exc:
        reason = f"internal error ({type(exc).__name__}); failing closed"
    if reason is None:
        return EXIT_NO_OBJECTION
    print(f"Blocked by the {name} hook: {reason}", file=sys.stderr)
    return EXIT_BLOCK


def _parts(path: str) -> list[str]:
    normalized = path.replace("\\", "/")
    return [part.casefold() for part in normalized.split("/") if part not in ("", ".")]


def secret_reason(path: str) -> str | None:
    """Return why `path` names a secret or credential file, or None.

    Works on the text of the path only (no file system access), so it can also be
    used for words in shell commands. Comparison ignores case.
    """
    parts = _parts(path)
    if not parts:
        return None
    name = parts[-1]
    if name == ".env" or name.startswith(".env."):
        return f"environment file ({parts[-1]})"
    if name.endswith(SECRET_SUFFIXES):
        return f"key or certificate file ({parts[-1]})"
    for index, part in enumerate(parts):
        if part in SECRET_DIRECTORIES:
            return "path inside a secrets directory"
        if part in CREDENTIAL_DIRECTORIES:
            return f"path inside a credentials directory ({part})"
        if part == ".config" and index + 1 < len(parts) and parts[index + 1] == "gh":
            return "GitHub CLI credentials directory"
    return None


def write_protected_reason(path: str) -> str | None:
    if any(part in WRITE_PROTECTED_DIRECTORIES for part in _parts(path)):
        return "path inside a .git directory"
    return None


def candidate_paths(raw: str, cwd: str | None) -> list[str]:
    """Return the lexical and the fully resolved form of a path.

    The resolved form follows symbolic links and, on Windows, junctions
    (`os.path.realpath`), so a link inside the project that points at a protected
    file is caught as well. Both forms are checked by the callers.
    """
    expanded = os.path.expanduser(raw)
    path = Path(expanded)
    if not path.is_absolute() and cwd:
        path = Path(cwd) / path
    lexical = os.path.normpath(str(path))
    candidates = [lexical]
    try:
        resolved = os.path.realpath(lexical)
    except (OSError, ValueError):
        resolved = lexical
    if resolved != lexical:
        candidates.append(resolved)
    return candidates


def is_inside(path: str, root: str) -> bool:
    """True if `path` is `root` or below it (case-insensitive on Windows)."""
    path_n = os.path.normcase(os.path.normpath(path))
    root_n = os.path.normcase(os.path.normpath(root))
    try:
        return os.path.commonpath([path_n, root_n]) == root_n
    except ValueError:  # different drives on Windows
        return False
