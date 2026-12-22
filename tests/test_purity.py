"""Purity and immutability checks (Spec 001 AC-11, REQ-8; Spec 002 AC-13, REQ-13).

The core modules must use the standard library only, without I/O, subprocess,
network, clock or randomness modules, and return frozen dataclasses. Only the
command line may read input, write output and read the clock.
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
PACKAGE = ROOT / "src" / "releasenote"
CORE = [PACKAGE / "commits.py", PACKAGE / "version.py"]
ALLOWED = {"__future__", "collections.abc", "dataclasses", "enum", "re", "releasenote.commits"}
# Spec 002: the exact imports of each new module (AC-13)
SPEC_002 = {
    "messages.py": {"__future__", "re", "typing"},
    "rendering.py": {
        "__future__", "collections.abc", "re", "releasenote.commits", "releasenote.version",
    },
    "cli.py": {
        "__future__", "argparse", "collections.abc", "contextlib", "datetime", "enum", "re", "sys",
        "typing", "releasenote.rendering", "releasenote.commits", "releasenote.messages",
        "releasenote.version",
    },
    "__main__.py": {"sys", "releasenote.cli"},
    "__init__.py": set(),
}  # fmt: skip
PURE = [*CORE, PACKAGE / "messages.py", PACKAGE / "rendering.py"]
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


@pytest.mark.parametrize("name", SPEC_002)
def test_spec_002_modules_import_exactly_the_listed_modules(name: str) -> None:
    """Spec 002 AC-13: standard library and own modules only; pure modules have no I/O."""
    modules = imported_modules(PACKAGE / name)
    assert modules == SPEC_002[name]
    for module in modules:
        top = module.split(".")[0]
        assert top == "releasenote" or top in sys.stdlib_module_names, module
    if name in ("messages.py", "rendering.py"):
        assert not {m.split(".")[0] for m in modules} & DENIED
    else:
        assert not modules & (DENIED - {"datetime", "sys"})


@pytest.mark.parametrize(
    ("name", "sys_names"),
    [("cli.py", {"stdin", "stdout", "stderr"}), ("__main__.py", {"exit"})],
)
def test_command_line_has_no_dynamic_code(name: str, sys_names: set[str]) -> None:
    """Spec 002 AC-13: a check against mistakes, not a sandbox. No name that runs code or
    loads modules, only the expected parts of `sys`, and files are opened to read only."""
    tree = ast.parse((PACKAGE / name).read_text(encoding="utf-8"))
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    forbidden = {"__import__", "__builtins__", "eval", "exec", "compile", "globals", "vars"}
    assert not names & (forbidden | {"input", "print"})
    used = {
        node.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == "sys"
    }
    assert used == sys_names
    opened = [
        [ast.unparse(arg) for arg in node.args[1:]]
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and "open" in ast.unparse(node.func)
    ]
    assert opened == ([["'rb'"]] if name == "cli.py" else [])
    # no simple indirect form: `from sys import modules`, an alias of `open`, `getattr`
    nodes = list(ast.walk(tree))
    assert not [n for n in nodes if isinstance(n, ast.ImportFrom) and n.module == "sys"]
    assert len([n for n in nodes if isinstance(n, ast.Name) and n.id == "open"]) == len(opened)
    lookups = [
        ast.unparse(n)
        for n in nodes
        if isinstance(n, ast.Call) and "getattr" in ast.unparse(n.func)
    ]
    assert lookups == (["getattr(exc, 'strerror', None)"] if name == "cli.py" else [])


def test_every_module_is_covered_by_an_import_check() -> None:
    """Spec 002 AC-13: a new module cannot escape these checks."""
    found = {p.relative_to(PACKAGE).as_posix() for p in PACKAGE.glob("**/*.py")}
    assert found == {p.name for p in CORE} | set(SPEC_002)


@pytest.mark.parametrize("path", PURE, ids=lambda p: p.name)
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
