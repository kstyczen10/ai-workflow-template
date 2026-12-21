"""Format, safety and wiring checks for the project skills in .claude/skills/ (M5).

These tests check the skill files only. What a skill produces depends on the model
and is verified manually (docs/reports/M5-spec-workflow.md).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from conftest import ROOT

SKILLS_DIR = ROOT / ".claude" / "skills"
EXPECTED_SKILLS = {"write-spec", "write-adr", "prepare-pr"}
REQUIRED_KEYS = {"name", "description", "argument-hint", "disable-model-invocation"}
# allowed-tools would pre-approve tools even in untrusted -p runs; hooks, model,
# context, agent and shell change how or where the skill runs. None are used.
FORBIDDEN_KEYS = {
    "allowed-tools",
    "disallowed-tools",
    "hooks",
    "model",
    "effort",
    "context",
    "agent",
    "background",
    "shell",
    "paths",
    "user-invocable",
}
FORBIDDEN_TEXT = ("--no-verify", "bypassPermissions", "dangerously", "--force", "push -f")
# `!`cmd`` at line start or after whitespace, and ```! blocks: dynamic shell injection.
INJECTION = re.compile(r"(^|\s)!`|^\s*```!", re.MULTILINE)
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
MAX_LINES = 150
MAX_DESCRIPTION = 300


def parse_skill(path: Path) -> tuple[dict[str, str], str]:
    """Parse the simple `key: value` frontmatter this project allows, and the body."""
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    assert lines and lines[0] == "---", f"{path}: frontmatter must start on line 1"
    end = lines.index("---", 1)
    fields: dict[str, str] = {}
    for line in lines[1:end]:
        key, separator, value = line.partition(":")
        assert separator and key == key.strip() and key, f"{path}: not 'key: value': {line!r}"
        assert key not in fields, f"{path}: duplicate key {key}"
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        fields[key] = value
    return fields, "\n".join(lines[end + 1 :])


def skill_paths() -> list[Path]:
    return sorted(SKILLS_DIR.glob("*/SKILL.md"))


def test_exactly_the_expected_skills() -> None:
    found = {path.parent.name for path in skill_paths()}
    assert found == EXPECTED_SKILLS
    extra = {p.name for p in SKILLS_DIR.iterdir()} - EXPECTED_SKILLS
    assert not extra, f"unexpected entries in .claude/skills: {extra}"


@pytest.mark.parametrize("path", skill_paths(), ids=lambda p: p.parent.name)
def test_frontmatter(path: Path) -> None:
    fields, _body = parse_skill(path)
    assert set(fields) == REQUIRED_KEYS, f"keys: {sorted(fields)}"
    assert fields["name"] == path.parent.name
    assert NAME.match(fields["name"])
    assert 20 <= len(fields["description"]) <= MAX_DESCRIPTION
    assert "<" not in fields["description"] and ">" not in fields["description"]
    assert fields["disable-model-invocation"] == "true", "skills are manual-only (D6)"
    assert not set(fields) & FORBIDDEN_KEYS


@pytest.mark.parametrize("path", skill_paths(), ids=lambda p: p.parent.name)
def test_no_shell_injection_or_bypass_text(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert not INJECTION.search(text), "dynamic shell injection is not allowed in skills"
    for word in FORBIDDEN_TEXT:
        assert word not in text, f"forbidden text: {word}"


@pytest.mark.parametrize("path", skill_paths(), ids=lambda p: p.parent.name)
def test_size_and_links(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert len(text.splitlines()) <= MAX_LINES
    links = LINK.findall(text)
    assert links, "a skill must link to the template or rules it uses"
    for target in links:
        assert not target.startswith(("http:", "https:")), f"external link: {target}"
        assert (path.parent / target).resolve().exists(), f"broken link: {target}"


WIRING = {
    "write-spec": [
        "ExitPlanMode",
        "specs/_template/<stage>.md",
        "Never create a new directory for these stages",
        "reuse it",
        "requires `spec.md` with status `Approved",
        "requires `plan.md` with status `Approved",
        "explicit permission",
        "Never write `Approved`",
        "tests/framework/test_spec_templates.py",
        "Never commit, push or open a pull request",
    ],
    "write-adr": [
        "ExitPlanMode",
        "docs/adr/TEMPLATE.md",
        "Status: Proposed",
        "Never edit the body of an accepted ADR",
        "explicitly approves",
        "Never commit, push or open a pull request",
    ],
    "prepare-pr": [
        "preflight.py --base <base>",
        "committed (since the merge base), staged, unstaged and",
        "untracked changes, including the old and new names of renames",
        "git --literal-pathspecs diff --no-ext-diff --no-textconv --cached -- <paths>",
        "the Read tool for untracked safe files",
        "pull_request_template.md",
        "build/pr/PR_BODY.md",
        "uv run --locked pytest",
        "uv run --locked pre-commit run --all-files",
        "NOT VERIFIED",
        "H3",
        "never runs `git add`, `git commit`",
    ],
}


@pytest.mark.parametrize("skill", sorted(WIRING))
def test_skill_states_its_rules(skill: str) -> None:
    text = (SKILLS_DIR / skill / "SKILL.md").read_text(encoding="utf-8")
    for phrase in WIRING[skill]:
        assert phrase in text, f"{skill}: missing rule {phrase!r}"


def test_pr_draft_location_is_gitignored() -> None:
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "build/" in gitignore


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("Run !`git status` now", True),
        ("!`date`", True),
        ("```!\ngit status\n```", True),
        ("Use `git status` here", False),
        ("Wow!`not injection`", False),
    ],
)
def test_injection_pattern(text: str, found: bool) -> None:
    assert bool(INJECTION.search(text)) is found
