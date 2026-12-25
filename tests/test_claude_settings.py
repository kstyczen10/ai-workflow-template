"""Structural and policy checks for the project Claude Code settings (.claude/settings.json).

These tests check the configuration file only. They do not prove that Claude Code
enforces the rules at runtime; see docs/security-model.md for live verification.
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SETTINGS_PATH = ROOT / ".claude" / "settings.json"
SCHEMA_URL = "https://json.schemastore.org/claude-code-settings.json"

# Tool(specifier) or a bare tool name; specifier must not be empty.
RULE = re.compile(r"^[A-Za-z]+(\(.+\))?$")
SHELLS = ("Bash", "PowerShell")


@pytest.fixture(scope="module")
def settings() -> dict:
    return json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def permissions(settings: dict) -> dict:
    return settings["permissions"]


def test_schema_reference(settings: dict) -> None:
    assert settings["$schema"] == SCHEMA_URL


def test_only_expected_keys(settings: dict, permissions: dict) -> None:
    # hooks: M4; disableSkillShellExecution: M5 (decision D3b)
    assert set(settings) == {"$schema", "permissions", "hooks", "disableSkillShellExecution"}
    assert set(permissions) == {"disableBypassPermissionsMode", "allow", "ask", "deny"}


def test_bypass_mode_disabled_and_never_selected(settings: dict, permissions: dict) -> None:
    assert permissions["disableBypassPermissionsMode"] == "disable"
    assert "defaultMode" not in permissions
    assert "bypassPermissions" not in json.dumps(settings)


@pytest.mark.parametrize("kind", ["allow", "ask", "deny"])
def test_rules_are_well_formed_and_unique(permissions: dict, kind: str) -> None:
    rules = permissions[kind]
    assert rules, f"{kind} must not be empty"
    assert len(rules) == len(set(rules)), f"duplicate rules in {kind}"
    for rule in rules:
        assert RULE.match(rule), f"malformed rule: {rule}"
        assert ":*" not in rule, f"use the space wildcard form: {rule}"


def test_no_rule_in_two_lists(permissions: dict) -> None:
    allow, ask, deny = (set(permissions[k]) for k in ("allow", "ask", "deny"))
    assert not (allow & ask or allow & deny or ask & deny)


def test_allow_has_no_unrestricted_wildcards(permissions: dict) -> None:
    for rule in permissions["allow"]:
        assert "(" in rule, f"bare tool allowed: {rule}"
        specifier = rule[rule.index("(") + 1 : -1].strip()
        assert specifier not in {"*", "**", ""}, f"unrestricted allow: {rule}"
        assert not specifier.startswith("*"), f"leading wildcard in allow: {rule}"


def test_allow_contains_no_state_changing_git_or_network(permissions: dict) -> None:
    risky = ("git commit", "git push", "git merge", "git reset", "gh ", "curl", "wget")
    for rule in permissions["allow"]:
        assert not any(word in rule for word in risky), f"risky allow: {rule}"


@pytest.mark.parametrize("shell", SHELLS)
@pytest.mark.parametrize("command", ["git commit", "git push", "gh pr create"])
def test_commit_push_and_pr_creation_require_prompt(
    permissions: dict, shell: str, command: str
) -> None:
    assert f"{shell}({command} *)" in permissions["ask"]


@pytest.mark.parametrize("shell", SHELLS)
@pytest.mark.parametrize("command", ["git tag", "gh release"])
def test_tags_and_releases_require_prompt(permissions: dict, shell: str, command: str) -> None:
    assert f"{shell}({command} *)" in permissions["ask"]


@pytest.mark.parametrize("shell", SHELLS)
@pytest.mark.parametrize(
    "command",
    ["gh pr merge", "git push --force", "git push -f", "git reset --hard", "git clean"],
)
def test_merge_and_destructive_git_denied(permissions: dict, shell: str, command: str) -> None:
    assert f"{shell}({command} *)" in permissions["deny"]


def test_file_deletion_denied_in_both_shells(permissions: dict) -> None:
    # PowerShell has no direct `rm -rf` rule: aliases such as rm, del, ri and rd are
    # canonicalised to Remove-Item, so one rule covers them (regression, PR #5 review).
    assert "Bash(rm -rf *)" in permissions["deny"]
    assert "PowerShell(Remove-Item *)" in permissions["deny"]


def test_file_deletion_never_allowed_or_merely_asked(permissions: dict) -> None:
    for kind in ("allow", "ask"):
        for rule in permissions[kind]:
            assert "Remove-Item" not in rule, f"deletion in {kind}: {rule}"
            assert "rm -" not in rule, f"deletion in {kind}: {rule}"


@pytest.mark.parametrize(
    "rule", ["Read(.env)", "Read(.env.*)", "Read(**/secrets/**)", "Read(~/.ssh/**)"]
)
def test_sensitive_reads_denied(permissions: dict, rule: str) -> None:
    assert rule in permissions["deny"]


@pytest.mark.parametrize(
    "rule",
    [
        "Edit(.claude/**)",
        "Edit(.github/**)",
        "Edit(.pre-commit-config.yaml)",
        "Edit(.mcp.json)",
        "Edit(pyproject.toml)",
        "Edit(AGENTS.md)",
        "Edit(CLAUDE.md)",
        "Edit(SECURITY.md)",
    ],
)
def test_security_configuration_edits_require_prompt(permissions: dict, rule: str) -> None:
    assert rule in permissions["ask"]


def test_ask_does_not_shadow_allowed_commands(permissions: dict) -> None:
    # Rules are evaluated deny, then ask, then allow: a broad ask rule would turn an
    # allowed command into a prompt. Check each allowed prefix against ask prefixes.
    def prefix(rule: str) -> str:
        return rule.split("(", 1)[0] + "(" + rule.split("(", 1)[1].rstrip(")").rstrip("*").strip()

    ask_prefixes = [prefix(r) for r in permissions["ask"] if r.endswith(" *)")]
    for rule in permissions["allow"]:
        allowed = prefix(rule)
        shadowing = [a for a in ask_prefixes if allowed.startswith(a)]
        assert not shadowing, f"{rule} is shadowed by ask rule(s) {shadowing}"


def test_local_settings_are_gitignored() -> None:
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".claude/settings.local.json" in ignored
    assert "CLAUDE.local.md" in ignored


def test_skill_shell_execution_disabled(settings: dict) -> None:
    """Skill `!` injection runs without prompts and without PreToolUse hooks (M5)."""
    assert settings["disableSkillShellExecution"] is True


@pytest.mark.parametrize("rule", ["Bash(rm *)", "Bash(rmdir *)"])
def test_plain_removal_prompts_even_in_accept_edits(permissions: dict, rule: str) -> None:
    """acceptEdits auto-approves rm/rmdir; an ask rule is never auto-approved (M5)."""
    assert rule in permissions["ask"]
    assert "Bash(rm -rf *)" in permissions["deny"]
