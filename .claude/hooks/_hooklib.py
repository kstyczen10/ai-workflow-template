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
from dataclasses import dataclass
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
    except PathResolutionError as exc:
        reason = f"{exc}; failing closed"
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


class PathResolutionError(HookInputError):
    """A path is a network path, ambiguous, or could not be resolved."""


NETWORK_PREFIXES = ("\\\\", "//", "\\/", "/\\")
URL_SCHEMES = ("file:", "smb:", "http:", "https:", "ftp:")


def network_path_reason(path: str) -> str | None:
    """Return why `path` is an explicit network, device or URL path, or None.

    Checked on the text only, before any file system call: on Windows, merely
    resolving a UNC path can contact the remote host and send credentials.
    Mapped network drives (for example `Z:`) cannot be recognised from the text.
    """
    text = path.strip()
    if text.startswith(NETWORK_PREFIXES):
        return "network or device path (UNC); not resolved"
    if text.casefold().startswith(URL_SCHEMES):
        return "URL instead of a local path; not resolved"
    return None


@dataclass(frozen=True)
class ResolvedPath:
    """The forms of one path that a decision must take into account.

    - `lexical`: absolute path with `.` and `..` collapsed as text.
    - `physical`: what the operating system opens for the path as given (links
      followed component by component, so `link/..` leaves the link's target on
      POSIX; on Windows `..` is collapsed first, as the Win32 API does).
    - `logical`: the lexical form with links resolved.
    """

    lexical: str
    physical: str
    logical: str

    @property
    def ambiguous(self) -> bool:
        return os.path.normcase(self.physical) != os.path.normcase(self.logical)

    def forms(self) -> tuple[str, ...]:
        return (self.lexical, self.physical, self.logical)


def _strip_trailing_separators(path: str) -> str:
    drive, rest = os.path.splitdrive(path)
    trimmed = rest.rstrip("\\/")
    return drive + trimmed if trimmed else path


def _resolve_existing(path: str) -> str:
    """Resolve the deepest existing ancestor strictly and append the missing tail.

    A missing tail is a genuinely new target (for example a file to be written).
    `..` inside a missing tail cannot be resolved reliably and is rejected.
    Any resolution error propagates; callers fail closed.
    """
    current = _strip_trailing_separators(path)
    tail: list[str] = []
    while not os.path.lexists(current):
        head, name = os.path.split(current)
        if not name or head == current:
            break
        tail.append(name)
        current = head
    if os.pardir in tail:
        raise PathResolutionError("'..' after a missing directory; cannot resolve reliably")
    base = os.path.realpath(current, strict=True)
    return os.path.join(base, *reversed(tail)) if tail else base


def _is_anchored(path: str) -> bool:
    """True for absolute paths and, on Windows, rooted paths such as `/project`.

    Python 3.13 no longer treats a rooted path without a drive as absolute on
    Windows; the hooks keep the 3.12 behaviour (the current drive) on both versions.
    """
    return os.path.isabs(path) or path[:1] in ("/", "\\")


def resolve_path(raw: str, cwd: str | None) -> ResolvedPath:
    """Resolve a tool path without collapsing `..` before following links.

    Raises PathResolutionError for network paths (before any file system access),
    drive-relative or unanchored relative paths, and any resolution failure.
    """
    reason = network_path_reason(raw)
    if reason:
        raise PathResolutionError(reason)
    expanded = os.path.expanduser(raw)
    if network_path_reason(expanded):
        raise PathResolutionError("network or device path (UNC); not resolved")
    if not _is_anchored(expanded):
        if os.path.splitdrive(expanded)[0]:
            raise PathResolutionError("drive-relative path; cannot resolve reliably")
        if not cwd or not _is_anchored(cwd) or network_path_reason(cwd):
            raise PathResolutionError("relative path without a usable working directory")
        expanded = os.path.join(cwd, expanded)
    lexical = os.path.normpath(expanded)
    if network_path_reason(lexical):
        raise PathResolutionError("network or device path (UNC); not resolved")
    try:
        physical = _resolve_existing(expanded)
        logical = _resolve_existing(lexical)
    except PathResolutionError:
        raise
    except (OSError, ValueError, RuntimeError) as exc:
        raise PathResolutionError(f"path could not be resolved ({type(exc).__name__})") from None
    for resolved in (physical, logical):
        if network_path_reason(resolved):
            raise PathResolutionError("path resolves to a network location")
    return ResolvedPath(lexical, physical, logical)


def is_inside(path: str, root: str) -> bool:
    """True if `path` is `root` or below it (case-insensitive on Windows)."""
    path_n = os.path.normcase(os.path.normpath(path))
    root_n = os.path.normcase(os.path.normpath(root))
    try:
        return os.path.commonpath([path_n, root_n]) == root_n
    except ValueError:  # different drives on Windows
        return False
