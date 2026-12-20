"""Tests for `.claude/hooks/format_python.py`. All files live in a temporary project."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import _hooklib
import format_python
import pytest
from conftest import MALFORMED_INPUTS, call_without_filesystem, event, run_hook

UGLY = "x = {  'a':1 }\n"
PRETTY = 'x = {"a": 1}\n'


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "project with spaces"
    root.mkdir()
    return root


def env_for(root: Path | None) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
    if root is not None:
        env["CLAUDE_PROJECT_DIR"] = str(root)
    return env


def post_edit(path: Path, tool: str = "Edit", cwd: Path | None = None) -> dict:
    payload = event(tool, {"file_path": str(path)}, cwd=str(cwd) if cwd else None)
    payload["hook_event_name"] = "PostToolUse"
    payload["tool_response"] = {"filePath": str(path), "success": True}
    return payload


def format_hook(payload: dict | bytes, root: Path | None):
    return run_hook("format_python.py", payload, env=env_for(root))


@pytest.mark.parametrize("tool", ["Edit", "Write", "MultiEdit"])
def test_formats_python_file_inside_project(project: Path, tool: str) -> None:
    target = project / "pkg" / "module.py"
    target.parent.mkdir()
    target.write_text(UGLY, encoding="utf-8")
    run = format_hook(post_edit(target, tool), project)
    assert run.returncode == 0, run.stderr
    assert target.read_text(encoding="utf-8") == PRETTY


def test_relative_path_is_resolved_against_cwd(project: Path) -> None:
    target = project / "module.pyi"
    target.write_text(UGLY, encoding="utf-8")
    payload = post_edit(Path("module.pyi"), cwd=project)
    assert format_hook(payload, project).returncode == 0
    assert target.read_text(encoding="utf-8") == PRETTY


def test_non_python_file_is_untouched(project: Path) -> None:
    target = project / "notes.md"
    target.write_text(UGLY, encoding="utf-8")
    assert format_hook(post_edit(target), project).returncode == 0
    assert target.read_text(encoding="utf-8") == UGLY


def test_file_outside_project_is_untouched(project: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside.py"
    outside.write_text(UGLY, encoding="utf-8")
    assert format_hook(post_edit(outside), project).returncode == 0
    assert outside.read_text(encoding="utf-8") == UGLY


def test_traversal_out_of_project_is_untouched(project: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside.py"
    outside.write_text(UGLY, encoding="utf-8")
    sneaky = project / "sub" / ".." / ".." / "outside.py"
    assert format_hook(post_edit(sneaky), project).returncode == 0
    assert outside.read_text(encoding="utf-8") == UGLY


@pytest.mark.parametrize(
    "relative", ["secrets/conf.py", ".git/hooks/x.py", ".venv/lib/x.py", "node_modules/x.py"]
)
def test_protected_and_tool_directories_are_untouched(project: Path, relative: str) -> None:
    target = project / relative
    target.parent.mkdir(parents=True)
    target.write_text(UGLY, encoding="utf-8")
    assert format_hook(post_edit(target), project).returncode == 0
    assert target.read_text(encoding="utf-8") == UGLY


def test_symlink_to_outside_file_is_untouched(
    project: Path, tmp_path: Path, symlink_or_skip
) -> None:
    outside = tmp_path / "outside.py"
    outside.write_text(UGLY, encoding="utf-8")
    link = project / "link.py"
    symlink_or_skip(link, outside)
    assert format_hook(post_edit(link), project).returncode == 0
    assert outside.read_text(encoding="utf-8") == UGLY


def test_symlink_inside_project_is_never_formatted(project: Path, symlink_or_skip) -> None:
    real = project / "real.py"
    real.write_text(UGLY, encoding="utf-8")
    link = project / "alias.py"
    symlink_or_skip(link, real)
    assert format_hook(post_edit(link), project).returncode == 0
    assert real.read_text(encoding="utf-8") == UGLY


def test_symlinked_directory_to_outside_is_untouched(
    project: Path, tmp_path: Path, symlink_or_skip
) -> None:
    outside_dir = tmp_path / "outside_dir"
    outside_dir.mkdir()
    outside = outside_dir / "m.py"
    outside.write_text(UGLY, encoding="utf-8")
    symlink_or_skip(project / "linked", outside_dir, directory=True)
    assert format_hook(post_edit(project / "linked" / "m.py"), project).returncode == 0
    assert outside.read_text(encoding="utf-8") == UGLY


@pytest.mark.skipif(sys.platform != "win32", reason="junctions exist only on Windows")
def test_junction_to_outside_is_untouched(project: Path, tmp_path: Path) -> None:
    import _winapi

    outside_dir = tmp_path / "outside_dir"
    outside_dir.mkdir()
    outside = outside_dir / "m.py"
    outside.write_text(UGLY, encoding="utf-8")
    _winapi.CreateJunction(str(outside_dir), str(project / "junction"))
    assert format_hook(post_edit(project / "junction" / "m.py"), project).returncode == 0
    assert outside.read_text(encoding="utf-8") == UGLY


def test_syntax_error_does_not_block(project: Path) -> None:
    target = project / "broken.py"
    target.write_text("def broken(:\n", encoding="utf-8")
    run = format_hook(post_edit(target), project)
    assert run.returncode == 0
    assert "ruff format failed" in run.stderr
    assert target.read_text(encoding="utf-8") == "def broken(:\n"


def test_missing_project_dir_skips(project: Path) -> None:
    target = project / "module.py"
    target.write_text(UGLY, encoding="utf-8")
    assert format_hook(post_edit(target), None).returncode == 0
    assert target.read_text(encoding="utf-8") == UGLY


def test_missing_file_skips(project: Path) -> None:
    assert format_hook(post_edit(project / "gone.py"), project).returncode == 0


@pytest.mark.parametrize("payload", MALFORMED_INPUTS, ids=range(len(MALFORMED_INPUTS)))
def test_malformed_input_never_blocks(payload: bytes, project: Path) -> None:
    run = format_hook(payload, project)
    assert run.returncode == 0
    assert run.stdout == ""


def test_formatting_runs_under_two_seconds(project: Path) -> None:
    target = project / "module.py"
    target.write_text(UGLY, encoding="utf-8")
    run = format_hook(post_edit(target), project)
    assert run.returncode == 0
    assert run.seconds < 2.0


# --- PR #6 review: unrelated or protected files must never be selected ------------


def test_link_followed_by_parent_never_formats_an_unrelated_file(
    project: Path, symlink_or_skip
) -> None:
    """`sub/../target.py` where `sub` links to `a/b`: lexically project/target.py,
    physically (POSIX) project/a/target.py."""
    real_dir = project / "a" / "b"
    real_dir.mkdir(parents=True)
    symlink_or_skip(project / "sub", real_dir, directory=True)
    lexical_target = project / "target.py"
    physical_target = project / "a" / "target.py"
    lexical_target.write_text(UGLY, encoding="utf-8")
    physical_target.write_text(UGLY, encoding="utf-8")
    raw = f"{project}{os.sep}sub{os.sep}..{os.sep}target.py"
    run = format_hook(post_edit(Path(raw)), project)
    assert run.returncode == 0
    if sys.platform == "win32":
        # Win32 collapses '..' first, so the edited file is project/target.py.
        assert lexical_target.read_text(encoding="utf-8") == PRETTY
        assert physical_target.read_text(encoding="utf-8") == UGLY
    else:
        # Ambiguous on POSIX: neither file may be touched.
        assert "differently" in run.stderr
        assert lexical_target.read_text(encoding="utf-8") == UGLY
        assert physical_target.read_text(encoding="utf-8") == UGLY


@pytest.mark.parametrize(
    "raw",
    [
        "\\\\server\\share\\module.py",
        "//server/share/module.py",
        "\\\\?\\UNC\\server\\share\\module.py",
        "file://server/share/module.py",
    ],
)
def test_network_path_is_skipped_without_lookup(raw: str, project: Path) -> None:
    payload = post_edit(Path("placeholder.py"))
    payload["tool_input"]["file_path"] = raw
    result, error, calls = call_without_filesystem(format_python.target, payload, str(project))
    assert calls == []
    assert error is None
    path, reason = result
    assert path is None
    assert "network" in reason


def test_network_project_dir_is_skipped_without_lookup() -> None:
    payload = post_edit(Path("C:/project/module.py"))
    result, error, calls = call_without_filesystem(
        format_python.target, payload, "\\\\server\\share\\project"
    )
    assert calls == []
    assert error is None
    assert result[0] is None


def test_resolution_error_skips(monkeypatch: pytest.MonkeyPatch, project: Path) -> None:
    target = project / "module.py"
    target.write_text(UGLY, encoding="utf-8")

    def broken(*_args, **_kwargs):
        raise _hooklib.PathResolutionError("path could not be resolved (OSError)")

    monkeypatch.setattr(format_python, "resolve_path", broken)
    path, reason = format_python.target(post_edit(target), str(project))
    assert path is None
    assert "not resolved" in reason


def test_protected_file_reached_through_link_is_untouched(project: Path, symlink_or_skip) -> None:
    secrets = project / "secrets"
    secrets.mkdir()
    (secrets / "conf.py").write_text(UGLY, encoding="utf-8")
    symlink_or_skip(project / "settings_dir", secrets, directory=True)
    assert format_hook(post_edit(project / "settings_dir" / "conf.py"), project).returncode == 0
    assert (secrets / "conf.py").read_text(encoding="utf-8") == UGLY
