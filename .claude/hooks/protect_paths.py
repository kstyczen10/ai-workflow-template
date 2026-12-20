"""PreToolUse hook: block file tools on secret, credential and Git-internal paths.

Matcher: Read|Edit|Write|MultiEdit|NotebookEdit|Grep. Fails closed (exit 2) on any
error. Paths are checked in lexical and resolved form (symlinks, Windows junctions),
at any location, including outside the project. Network (UNC) and device paths are
rejected before any file system access; paths that cannot be resolved, or that
resolve differently with and without following links, are blocked. Not covered:
Glob (file names only), shell access (see guard_shell.py), MCP tools, files opened
by other programs, and mapped network drives (indistinguishable from local drives).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# The hooks run with `python -I` (isolated mode), which leaves the script's own
# directory off sys.path; add it explicitly. A failed import blocks (exit 2).
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from _hooklib import (
        HookInputError,
        require_string,
        resolve_path,
        run_guard,
        secret_reason,
        write_protected_reason,
    )
except ImportError as exc:  # pragma: no cover - exercised via subprocess tests
    print(
        f"Blocked by the protect_paths hook: cannot load helpers ({exc}); failing closed",
        file=sys.stderr,
    )
    sys.exit(2)

# tool name -> (path field, required, is a write)
PATH_FIELDS: dict[str, tuple[str, bool, bool]] = {
    "Read": ("file_path", True, False),
    "Edit": ("file_path", True, True),
    "Write": ("file_path", True, True),
    "MultiEdit": ("file_path", True, True),
    "NotebookEdit": ("notebook_path", True, True),
    "Grep": ("path", False, False),
}


SECRET_GLOB_WORDS = (".env", ".pem", ".key", "secrets", ".ssh", ".aws")


def glob_mentions_secret(pattern: str) -> bool:
    lowered = pattern.casefold()
    return secret_reason(pattern) is not None or any(word in lowered for word in SECRET_GLOB_WORDS)


def check(event: dict) -> str | None:
    tool = event["tool_name"]
    tool_input = event["tool_input"]
    if tool not in PATH_FIELDS:
        return None  # outside this hook's matcher; nothing to judge
    field, required, is_write = PATH_FIELDS[tool]
    cwd = event.get("cwd") if isinstance(event.get("cwd"), str) else None

    if tool == "Grep":
        pattern = tool_input.get("glob")
        if pattern is not None:
            if not isinstance(pattern, str):
                raise HookInputError("invalid tool_input.glob")
            if glob_mentions_secret(pattern):
                return f"{tool} glob targets protected files ({pattern})"

    if field not in tool_input and not required:
        return None
    raw = require_string(tool_input, field)
    for path in (raw, os.path.expanduser(raw)):
        reason = secret_reason(path)
        if reason:
            return f"{tool} on a protected path: {reason}"
    # Network paths are rejected inside resolve_path before any file system access;
    # resolution errors raise PathResolutionError, which run_guard turns into a block.
    resolved = resolve_path(raw, cwd)
    if resolved.ambiguous:
        return (
            f"{tool} path resolves differently with and without following links "
            "(a link followed by '..'); failing closed"
        )
    for path in resolved.forms():
        reason = secret_reason(path)
        if reason:
            return f"{tool} on a protected path: {reason}"
        if is_write:
            reason = write_protected_reason(path)
            if reason:
                return f"{tool} would modify a protected path: {reason}"
    return None


def main() -> int:
    return run_guard("protect_paths", check)


if __name__ == "__main__":
    sys.exit(main())
