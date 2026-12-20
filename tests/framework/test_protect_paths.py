"""Tests for `.claude/hooks/protect_paths.py`. Only dummy files are created."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import _hooklib
import protect_paths
import pytest
from conftest import (
    MALFORMED_INPUTS,
    call_without_filesystem,
    event,
    is_event_for_other_tool,
    run_hook,
)

HOME = os.path.expanduser("~")

BLOCKED = [
    ("Read", {"file_path": "/project/.env"}),
    ("Read", {"file_path": "/project/config/.env.local"}),
    ("Read", {"file_path": "C:\\project\\.ENV"}),
    ("Read", {"file_path": "C:\\Users\\me\\.ssh\\id_ed25519"}),
    ("Read", {"file_path": "~/.ssh/config"}),
    ("Read", {"file_path": "~/.aws/credentials"}),
    ("Read", {"file_path": "~/.config/gh/hosts.yml"}),
    ("Read", {"file_path": "/srv/tls/server.pem"}),
    ("Read", {"file_path": "/srv/tls/private.KEY"}),
    ("Read", {"file_path": "/project/secrets/token.txt"}),
    ("Read", {"file_path": "/project/docs/../.env"}),
    ("Read", {"file_path": ".env"}),
    ("Edit", {"file_path": "/project/.env", "old_string": "a", "new_string": "b"}),
    ("Write", {"file_path": "/project/.env.production", "content": "x"}),
    ("MultiEdit", {"file_path": "/project/secrets/a.txt", "edits": []}),
    ("NotebookEdit", {"notebook_path": "/project/secrets/n.ipynb", "new_source": "x"}),
    ("Edit", {"file_path": "/project/.git/config", "old_string": "a", "new_string": "b"}),
    ("Write", {"file_path": "/project/.git/hooks/pre-commit", "content": "x"}),
    ("Grep", {"pattern": "TOKEN", "path": "/project/.env"}),
    ("Grep", {"pattern": "TOKEN", "glob": ".env*"}),
]

ALLOWED = [
    ("Read", {"file_path": "/project/README.md"}),
    ("Read", {"file_path": "/project/.envrc"}),
    ("Read", {"file_path": "/project/docs/environment.md"}),
    ("Read", {"file_path": "/project/src/keys.py"}),
    ("Read", {"file_path": "/project/secret.txt"}),
    ("Read", {"file_path": "/project/.git/config"}),
    ("Read", {"file_path": "/project/.github/workflows/ci.yml"}),
    ("Edit", {"file_path": "/project/src/app.py", "old_string": "a", "new_string": "b"}),
    ("Write", {"file_path": "/project/.gitignore", "content": "x"}),
    ("Grep", {"pattern": "TODO"}),
    ("Grep", {"pattern": "TODO", "path": "/project/src", "glob": "*.py"}),
    ("Bash", {"command": "cat .env"}),  # not this hook's tool; guard_shell covers it
]


@pytest.mark.parametrize(("tool", "tool_input"), BLOCKED)
def test_blocks_protected_paths(tool: str, tool_input: dict) -> None:
    assert protect_paths.check(event(tool, tool_input, cwd="/project")), tool_input


@pytest.mark.parametrize(("tool", "tool_input"), ALLOWED)
def test_allows_ordinary_paths(tool: str, tool_input: dict) -> None:
    assert protect_paths.check(event(tool, tool_input, cwd="/project")) is None


def test_env_outside_the_project_is_blocked(tmp_path: Path) -> None:
    outside = tmp_path / "elsewhere" / ".env"
    outside.parent.mkdir()
    outside.write_text("DUMMY_VALUE=not-a-secret\n", encoding="utf-8")
    run = run_hook("protect_paths.py", event("Read", {"file_path": str(outside)}))
    assert run.returncode == 2
    assert "environment file" in run.stderr


def test_symlink_to_secret_is_blocked(tmp_path: Path, symlink_or_skip) -> None:
    secret = tmp_path / ".env"
    secret.write_text("DUMMY_VALUE=not-a-secret\n", encoding="utf-8")
    link = tmp_path / "notes.txt"
    symlink_or_skip(link, secret)
    reason = protect_paths.check(event("Read", {"file_path": str(link)}))
    assert reason and "environment file" in reason


def test_directory_symlink_into_secrets_is_blocked(tmp_path: Path, symlink_or_skip) -> None:
    vault = tmp_path / "vault" / "secrets"
    vault.mkdir(parents=True)
    (vault / "a.txt").write_text("dummy\n", encoding="utf-8")
    link = tmp_path / "data"
    symlink_or_skip(link, vault, directory=True)
    assert protect_paths.check(event("Read", {"file_path": str(link / "a.txt")}))


@pytest.mark.skipif(sys.platform != "win32", reason="junctions exist only on Windows")
def test_windows_junction_into_protected_directory_is_blocked(tmp_path: Path) -> None:
    import _winapi

    vault = tmp_path / "vault" / "secrets"
    vault.mkdir(parents=True)
    (vault / "a.txt").write_text("dummy\n", encoding="utf-8")
    git_dir = tmp_path / "repo" / ".git"
    git_dir.mkdir(parents=True)
    _winapi.CreateJunction(str(vault), str(tmp_path / "data"))
    _winapi.CreateJunction(str(git_dir), str(tmp_path / "meta"))
    read = event("Read", {"file_path": str(tmp_path / "data" / "a.txt")})
    write = event("Write", {"file_path": str(tmp_path / "meta" / "config"), "content": "x"})
    assert protect_paths.check(read)
    assert protect_paths.check(write)


def test_blocked_exit_code_and_message() -> None:
    run = run_hook("protect_paths.py", event("Read", {"file_path": "/project/.env"}))
    assert run.returncode == 2
    assert "Blocked by the protect_paths hook" in run.stderr
    assert run.stdout == ""


def test_allowed_exit_code() -> None:
    run = run_hook("protect_paths.py", event("Read", {"file_path": "/project/README.md"}))
    assert (run.returncode, run.stdout, run.stderr) == (0, "", "")


@pytest.mark.parametrize("payload", MALFORMED_INPUTS, ids=range(len(MALFORMED_INPUTS)))
def test_malformed_input_fails_closed(payload: bytes) -> None:
    run = run_hook("protect_paths.py", payload)
    if is_event_for_other_tool(payload, set(protect_paths.PATH_FIELDS)):
        assert run.returncode == 0  # e.g. a Bash event: not this hook's business
    else:
        assert run.returncode == 2
        assert "failing closed" in run.stderr


@pytest.mark.parametrize(
    "tool_input",
    [{}, {"file_path": None}, {"file_path": 7}, {"file_path": "  "}],
)
def test_missing_or_invalid_path_fails_closed(tool_input: dict) -> None:
    run = run_hook("protect_paths.py", event("Edit", tool_input))
    assert run.returncode == 2


def test_invalid_grep_glob_fails_closed() -> None:
    run = run_hook("protect_paths.py", event("Grep", {"pattern": "x", "glob": 5}))
    assert run.returncode == 2


def test_subprocess_runs_under_two_seconds() -> None:
    run = run_hook("protect_paths.py", event("Read", {"file_path": "/project/README.md"}))
    assert run.returncode == 0
    assert run.seconds < 2.0


# --- PR #6 review: path resolution, ambiguity and network paths -------------------

NETWORK_PATHS = [
    "\\\\server\\share\\notes.txt",
    "//server/share/notes.txt",
    "\\\\?\\UNC\\server\\share\\notes.txt",
    "\\\\.\\pipe\\name",
    "\\\\?\\C:\\notes.txt",
    "file://server/share/notes.txt",
]


@pytest.mark.parametrize("raw", NETWORK_PATHS)
@pytest.mark.parametrize("tool", ["Read", "Write", "Grep"])
def test_network_paths_are_rejected_without_lookup(raw: str, tool: str) -> None:
    field = "path" if tool == "Grep" else "file_path"
    payload = event(tool, {field: raw, "pattern": "x", "content": "x"})
    _result, error, calls = call_without_filesystem(protect_paths.check, payload)
    assert calls == []
    assert isinstance(error, _hooklib.PathResolutionError)
    assert re.search(r"network|URL", str(error))


def test_relative_path_under_network_cwd_is_rejected_without_lookup() -> None:
    payload = event("Read", {"file_path": "notes.txt"}, cwd="\\\\server\\share")
    _result, error, calls = call_without_filesystem(protect_paths.check, payload)
    assert calls == []
    assert isinstance(error, _hooklib.PathResolutionError)


def test_lookup_recorder_detects_file_system_access(tmp_path: Path) -> None:
    """Guard against a vacuous recorder: a local path must be seen being resolved."""
    payload = event("Read", {"file_path": str(tmp_path / "notes.txt")})
    _result, error, calls = call_without_filesystem(protect_paths.check, payload)
    assert calls
    assert isinstance(error, _hooklib.PathResolutionError)


def test_network_path_blocks_end_to_end() -> None:
    run = run_hook("protect_paths.py", event("Read", {"file_path": "//server/share/a.txt"}))
    assert run.returncode == 2
    assert "network" in run.stderr


def test_resolution_error_fails_closed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    target = tmp_path / "notes.txt"
    target.write_text("dummy\n", encoding="utf-8")

    def broken(*_args, **_kwargs):
        raise OSError("simulated resolution failure")

    monkeypatch.setattr(os.path, "realpath", broken)
    with pytest.raises(_hooklib.PathResolutionError, match="could not be resolved"):
        protect_paths.check(event("Read", {"file_path": str(target)}))


def test_resolution_error_blocks_through_runner(monkeypatch, capsys) -> None:
    def broken(*_args, **_kwargs):
        raise _hooklib.PathResolutionError("path could not be resolved (OSError)")

    monkeypatch.setattr(protect_paths, "resolve_path", broken)
    payload = json.dumps(event("Read", {"file_path": "/project/notes.txt"})).encode()
    monkeypatch.setattr("sys.stdin", type("S", (), {"buffer": _Stream(payload)}))
    assert protect_paths.main() == 2
    assert "failing closed" in capsys.readouterr().err


class _Stream:
    def __init__(self, data: bytes) -> None:
        self.data = data

    def read(self, _size: int = -1) -> bytes:
        return self.data


@pytest.mark.parametrize("cwd", [None, "relative/dir"])
def test_relative_path_without_usable_cwd_fails_closed(cwd) -> None:
    payload = event("Read", {"file_path": "notes.txt"})
    payload["cwd"] = cwd
    with pytest.raises(_hooklib.PathResolutionError, match="working directory"):
        protect_paths.check(payload)


@pytest.mark.skipif(sys.platform != "win32", reason="drive-relative paths exist only on Windows")
def test_drive_relative_path_fails_closed() -> None:
    with pytest.raises(_hooklib.PathResolutionError, match="drive-relative"):
        protect_paths.check(event("Read", {"file_path": "C:notes.txt"}))


def test_new_write_target_in_new_directories_is_allowed(tmp_path: Path) -> None:
    target = tmp_path / "new" / "deeper" / "file.txt"
    assert protect_paths.check(event("Write", {"file_path": str(target), "content": "x"})) is None


def test_parent_component_after_missing_directory(tmp_path: Path) -> None:
    raw = f"{tmp_path}{os.sep}missing{os.sep}..{os.sep}file.txt"
    decision = event("Write", {"file_path": raw, "content": "x"})
    if sys.platform == "win32":
        # Windows collapses '..' as text before opening, so this is tmp_path/file.txt.
        assert protect_paths.check(decision) is None
    else:
        with pytest.raises(_hooklib.PathResolutionError, match="missing directory"):
            protect_paths.check(decision)


def test_link_followed_by_parent_component(tmp_path: Path, symlink_or_skip) -> None:
    """`data/../token.txt` where `data` links into a secrets directory."""
    vault = tmp_path / "vault" / "secrets" / "sub"
    vault.mkdir(parents=True)
    (vault.parent / "token.txt").write_text("dummy\n", encoding="utf-8")
    project = tmp_path / "project"
    project.mkdir()
    symlink_or_skip(project / "data", vault, directory=True)
    raw = f"{project}{os.sep}data{os.sep}..{os.sep}token.txt"
    decision = event("Read", {"file_path": raw})
    if sys.platform == "win32":
        # Win32 collapses '..' first: the target is project/token.txt (not protected).
        assert protect_paths.check(decision) is None
    else:
        # POSIX follows the link first: the target is vault/secrets/token.txt.
        reason = protect_paths.check(decision)
        assert reason and ("differently" in reason or "secrets" in reason)


@pytest.mark.skipif(sys.platform != "win32", reason="junctions exist only on Windows")
def test_junction_followed_by_parent_component_uses_windows_semantics(tmp_path: Path) -> None:
    import _winapi

    vault = tmp_path / "vault" / "secrets" / "sub"
    vault.mkdir(parents=True)
    (vault / "inner.txt").write_text("dummy\n", encoding="utf-8")
    project = tmp_path / "project"
    project.mkdir()
    (project / "README.md").write_text("dummy\n", encoding="utf-8")
    _winapi.CreateJunction(str(vault), str(project / "data"))
    through = f"{project}\\data\\inner.txt"
    back_out = f"{project}\\data\\..\\README.md"
    assert protect_paths.check(event("Read", {"file_path": through}))
    assert protect_paths.check(event("Read", {"file_path": back_out})) is None


def test_symlink_loop_fails_closed(tmp_path: Path, symlink_or_skip) -> None:
    first, second = tmp_path / "first", tmp_path / "second"
    symlink_or_skip(first, second)
    symlink_or_skip(second, first)
    run = run_hook("protect_paths.py", event("Read", {"file_path": str(first)}))
    assert run.returncode == 2
    assert "failing closed" in run.stderr
