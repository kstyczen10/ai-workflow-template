"""Purity and immutability checks for the Spec 001 modules (AC-11, REQ-8).

The core modules must use the standard library only, without I/O, subprocess,
network, clock or randomness modules, and return frozen dataclasses.
"""

from __future__ import annotations

import ast
import dataclasses
import sys
import tomllib
from pathlib import Path

import pytest

from releasenote.commits import Analysis, Commit, Footer, parse_commit
from releasenote.version import Version

ROOT = Path(__file__).resolve().parents[1]
CORE = [ROOT / "src" / "releasenote" / "commits.py", ROOT / "src" / "releasenote" / "version.py"]
ALLOWED = {"__future__", "collections.abc", "dataclasses", "enum", "re", "releasenote.commits"}
DENIED = {
    "builtins", "ctypes", "datetime", "glob", "http", "importlib", "io", "multiprocessing",
    "os", "pathlib", "random", "secrets", "shutil", "socket", "subprocess", "sys",
    "tempfile", "threading", "time", "urllib",
}  # fmt: skip


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, "relative imports are not used"
            names.add(node.module or "")
    return names


@pytest.mark.parametrize("path", CORE, ids=lambda p: p.name)
def test_core_imports_only_the_allowlist(path: Path) -> None:
    """AC-11: an AST allowlist; nothing from the denylist."""
    modules = imported_modules(path)
    assert modules <= ALLOWED, modules - ALLOWED
    assert not {m.split(".")[0] for m in modules} & DENIED


@pytest.mark.parametrize("path", CORE, ids=lambda p: p.name)
def test_core_has_no_dynamic_imports_or_builtin_io(path: Path) -> None:
    """AC-11: no __import__, open, eval, exec or input calls."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    calls = {
        node.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    assert not calls & {"__import__", "open", "eval", "exec", "input", "compile", "print"}


def test_allowlist_is_standard_library() -> None:
    """AC-11: every allowed module except the package itself is in the standard library."""
    for name in ALLOWED - {"releasenote.commits"}:
        assert name.split(".")[0] in sys.stdlib_module_names, name


def test_no_runtime_dependencies() -> None:
    """AC-11: pyproject.toml declares no dependencies."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["dependencies"] == []


def test_results_are_frozen() -> None:
    """AC-11: assigning to a field of any result raises FrozenInstanceError."""
    commit = parse_commit("feat: x\n\nRefs: #1")
    footer = commit.footers[0]
    analysis = Analysis(commits=(commit,), invalid=(), level=0)  # type: ignore[arg-type]
    version = Version(1, 2, 3)
    for value, field in [
        (commit, "type"),
        (footer, "value"),
        (analysis, "level"),
        (version, "major"),
    ]:
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(value, field, None)
    assert isinstance(commit, Commit) and isinstance(footer, Footer)
    assert isinstance(commit.footers, tuple) and isinstance(analysis.commits, tuple)
