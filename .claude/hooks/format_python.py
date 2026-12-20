"""PostToolUse hook: format a Python file that Claude has just edited or written.

Matcher: Edit|Write|MultiEdit. Fails open: it always exits 0 and only prints
warnings, so a formatter problem never blocks work. It formats only `.py`/`.pyi`
files that are regular files (not symbolic links), resolve unambiguously to a
location inside the project (`CLAUDE_PROJECT_DIR`), and are not protected or
tool-managed paths. Network paths and unresolvable paths are skipped.
Ruff is run from the interpreter that runs this hook (the project's locked
environment): no installation, no network.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from _hooklib import (
        HookInputError,
        PathResolutionError,
        is_inside,
        network_path_reason,
        read_event,
        resolve_path,
        secret_reason,
        write_protected_reason,
    )
except ImportError as exc:  # pragma: no cover - exercised via subprocess tests
    print(f"format_python hook skipped: cannot load helpers ({exc})", file=sys.stderr)
    sys.exit(0)

PYTHON_SUFFIXES = (".py", ".pyi")
SKIPPED_DIRECTORIES = {".git", ".venv", "venv", "node_modules", "__pycache__"}
FORMAT_TIMEOUT_SECONDS = 20


def target(event: dict, project_dir: str | None) -> tuple[Path | None, str]:
    """Return the file to format, or None with the reason it is skipped.

    The file is the one the operating system would open for the given path
    (`physical`). It is used only if the lexical, physical and logical forms all
    agree, are inside the project, are not protected or tool-managed, and the
    path is not itself a symbolic link. Any doubt means: skip.
    """
    if event["tool_name"] not in ("Edit", "Write", "MultiEdit"):
        return None, "not a file edit"
    raw = event["tool_input"].get("file_path")
    if not isinstance(raw, str) or not raw.strip():
        return None, "no file_path"
    if not raw.casefold().endswith(PYTHON_SUFFIXES):
        return None, "not a Python file"
    if network_path_reason(raw) or network_path_reason(os.path.expanduser(raw)):
        return None, "network path; not resolved"
    if not project_dir or network_path_reason(project_dir):
        return None, "CLAUDE_PROJECT_DIR is not set or not a local path"
    try:
        root = os.path.realpath(project_dir, strict=True)
        cwd = event.get("cwd") if isinstance(event.get("cwd"), str) else root
        resolved = resolve_path(raw, cwd)
    except (PathResolutionError, OSError, ValueError) as exc:
        return None, f"path not resolved ({exc})"
    if resolved.ambiguous:
        return None, "path resolves differently with and without following links"
    absolute = os.path.join(cwd, os.path.expanduser(raw))
    if os.path.islink(absolute) or os.path.islink(resolved.lexical):
        return None, "file is a symbolic link"
    if not os.path.isfile(resolved.physical):
        return None, "file does not exist"
    for candidate in resolved.forms():
        if not is_inside(candidate, root):
            return None, "file is outside the project"
        if secret_reason(candidate) or write_protected_reason(candidate):
            return None, "file is on a protected path"
        relative = Path(os.path.relpath(candidate, root))
        if any(part.casefold() in SKIPPED_DIRECTORIES for part in relative.parts):
            return None, "file is in a tool-managed directory"
    return Path(resolved.physical), ""


def main() -> int:
    try:
        event = read_event()
        path, reason = target(event, os.environ.get("CLAUDE_PROJECT_DIR"))
        if path is None:
            if reason.startswith("path not resolved") or "differently" in reason:
                print(f"format_python: skipped: {reason}", file=sys.stderr)
            return 0
        result = subprocess.run(  # noqa: S603 - fixed argument list, no shell
            [sys.executable, "-I", "-m", "ruff", "format", "--force-exclude", "--quiet", str(path)],
            cwd=os.path.realpath(os.environ["CLAUDE_PROJECT_DIR"]),
            capture_output=True,
            text=True,
            timeout=FORMAT_TIMEOUT_SECONDS,
            check=False,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip().splitlines()
            print(f"format_python: ruff format failed: {detail[:1]}", file=sys.stderr)
    except HookInputError as exc:
        print(f"format_python: ignored invalid input ({exc})", file=sys.stderr)
    except subprocess.TimeoutExpired:
        print("format_python: ruff format timed out", file=sys.stderr)
    except Exception as exc:
        print(f"format_python: skipped after error ({type(exc).__name__})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
