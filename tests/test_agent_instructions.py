"""Checks for the agent instruction files (AGENTS.md, CLAUDE.md) and their links."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / "AGENTS.md"
CLAUDE = ROOT / "CLAUDE.md"
LINE_BUDGET = 200

# Markdown links [text](target); external URLs and pure anchors are skipped.
LINK = re.compile(r"\]\(([^)\s]+)\)")
# A Claude Code import is "@path" outside code spans; code spans are removed first.
CODE_SPAN = re.compile(r"`[^`]*`")
IMPORT = re.compile(r"(?:^|\s)@(\S+)")


def _lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def test_combined_line_budget() -> None:
    total = len(_lines(AGENTS)) + len(_lines(CLAUDE))
    assert total <= LINE_BUDGET, f"{total} lines exceed the budget of {LINE_BUDGET}"


def test_claude_md_imports_agents_md_first() -> None:
    assert _lines(CLAUDE)[0].strip() == "@AGENTS.md"


@pytest.mark.parametrize("path", [AGENTS, CLAUDE], ids=lambda p: p.name)
def test_no_unexpected_imports(path: Path) -> None:
    allowed = {"AGENTS.md"} if path == CLAUDE else set()
    imports = set()
    for line in _lines(path):
        imports.update(IMPORT.findall(CODE_SPAN.sub("", line)))
    assert imports <= allowed, f"unexpected imports in {path.name}: {imports - allowed}"


@pytest.mark.parametrize(
    "path",
    [AGENTS, CLAUDE, ROOT / "docs" / "context-engineering.md"],
    ids=lambda p: p.name,
)
def test_relative_links_resolve(path: Path) -> None:
    missing = []
    for target in LINK.findall(path.read_text(encoding="utf-8")):
        if target.startswith(("http://", "https://", "#", "<")):
            continue
        if not (path.parent / target.split("#")[0]).exists():
            missing.append(target)
    assert not missing, f"broken links in {path.name}: {missing}"
