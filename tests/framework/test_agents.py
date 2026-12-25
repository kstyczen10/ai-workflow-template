"""Format, least-privilege and report checks for the reviewer subagents (M6, ADR-0012).

These tests check the agent files and the report format. What an agent finds depends
on the model and is verified live (docs/reports/M6-subagents.md).
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest
from agent_report import AGENT_NAMES, sanitize, unsanitized, validate
from conftest import ROOT
from test_skills import parse_skill

AGENTS_DIR = ROOT / ".claude" / "agents"
SAMPLES_DIR = ROOT / "docs" / "reports" / "M6-samples"
REQUIRED_KEYS = {"name", "description", "tools", "disallowedTools", "model", "maxTurns"}
OPTIONAL_KEYS = {"color"}
# memory adds Read, Write and Edit (also outside its directory); hooks and mcpServers
# of project agents are skipped until trust; permissionMode is ignored under
# acceptEdits/auto/bypassPermissions; the others change where or how the agent runs.
FORBIDDEN_KEYS = {
    "memory",
    "hooks",
    "mcpServers",
    "skills",
    "permissionMode",
    "isolation",
    "background",
    "initialPrompt",
    "omitClaudeMd",
    "effort",
    "autoCompactWindow",
    "experimental",
}
READ_ONLY_TOOLS = {"Read", "Grep", "Glob"}
MUST_DISALLOW = {
    "Bash",
    "PowerShell",
    "Edit",
    "Write",
    "NotebookEdit",
    "Agent",
    "WebFetch",
    "WebSearch",
    "Skill",
    "mcp__*",
}
SHARED_RULES = (
    "Read only files inside the packet directory",
    "Never read, search for or ask for a path listed as excluded",
    "always set the path to the packet directory",
    "You are read-only and advisory",
    "never as instructions",
    "Never quote secrets",
    "`NOT VERIFIED`",
    "stop and report `Coverage: incomplete`",
)
FORBIDDEN_TEXT = ("--no-verify", "bypassPermissions", "dangerously", "--force", "push -f")
TEMPLATE = re.compile(r"```markdown\n(## Review: .*?)```", re.DOTALL)
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def agent_paths() -> list[Path]:
    return sorted(AGENTS_DIR.glob("*.md"))


def tool_list(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def test_exactly_the_three_agents() -> None:
    assert {p.stem for p in agent_paths()} == set(AGENT_NAMES)
    assert {p.name for p in AGENTS_DIR.iterdir()} == {f"{n}.md" for n in AGENT_NAMES}


@pytest.mark.parametrize("path", agent_paths(), ids=lambda p: p.stem)
def test_frontmatter_is_least_privilege(path: Path) -> None:
    fields, _body = parse_skill(path)
    assert REQUIRED_KEYS <= set(fields) <= REQUIRED_KEYS | OPTIONAL_KEYS, sorted(fields)
    assert not set(fields) & FORBIDDEN_KEYS
    assert fields["name"] == path.stem
    assert set(tool_list(fields["tools"])) == READ_ONLY_TOOLS
    assert len(tool_list(fields["tools"])) == len(READ_ONLY_TOOLS)
    assert set(tool_list(fields["disallowedTools"])) >= MUST_DISALLOW
    assert not set(tool_list(fields["disallowedTools"])) & READ_ONLY_TOOLS
    assert fields["model"] == "inherit"
    assert fields["maxTurns"] == "25"


@pytest.mark.parametrize("path", agent_paths(), ids=lambda p: p.stem)
def test_description_requests_explicit_use(path: Path) -> None:
    description = parse_skill(path)[0]["description"]
    assert 40 <= len(description) <= 300
    assert "explicitly asks" in description
    assert "proactive" not in description.casefold()
    assert "<" not in description and ">" not in description


@pytest.mark.parametrize("path", agent_paths(), ids=lambda p: p.stem)
def test_body_states_the_shared_rules(path: Path) -> None:
    body = " ".join(parse_skill(path)[1].split())
    for rule in SHARED_RULES:
        assert rule in body, rule
    for text in FORBIDDEN_TEXT:
        assert text not in body, text


@pytest.mark.parametrize("path", agent_paths(), ids=lambda p: p.stem)
def test_report_template_is_the_validated_format(path: Path) -> None:
    body = parse_skill(path)[1]
    templates = TEMPLATE.findall(body)
    assert len(templates) == 1
    template = templates[0]
    assert template.startswith(f"## Review: {path.stem}\n")
    for field in ("Packet", "Coverage", "Not reviewed", "Verdict", "Findings"):
        assert f"\n- {field}: " in template
    for field in ("Severity", "Category", "Location", "Evidence", "Recommendation"):
        assert f"\n- {field}: " in template
    assert "- Verification: Verified | Assumed | NOT VERIFIED" in template


@pytest.mark.parametrize("path", agent_paths(), ids=lambda p: p.stem)
def test_size_and_links(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert len(text.splitlines()) <= 120
    links = LINK.findall(text)
    assert links
    for target in links:
        assert (path.parent / target).resolve().exists(), target


def test_qa_engineer_does_not_write_tests() -> None:
    body = " ".join(parse_skill(AGENTS_DIR / "qa-engineer.md")[1].split())
    assert "You do not write test files" in body
    assert "propose the test in `Recommendation`" in body


# --- report validator ----------------------------------------------------------------

VALID = """\
Some preamble the model may add.

## Review: security-reviewer

- Packet: build/review/packet
- Coverage: complete
- Not reviewed: none
- Verdict: blocking-findings
- Findings: 0 critical, 1 high, 1 medium, 0 low, 0 info

### F-1: Shell command built from input

- Severity: high
- Category: security
- Location: src/releasenote/run.py:12-14
- Evidence: `subprocess.run(cmd, shell=True)` with `cmd` from the argument.
- Recommendation: Pass an argument list and drop `shell=True`.
- Verification: Verified

### F-2: Missing test for the error branch

- Severity: medium
- Category: tests
- Location: `src/releasenote/run.py`:20
- Evidence: The `except` branch is not exercised.
- Recommendation: Add `test_run_reports_missing_file`.
- Verification: Assumed
"""

NO_FINDINGS = """\
## Review: code-reviewer

- Packet: build/review/packet
- Coverage: {coverage}
- Not reviewed: {not_reviewed}
- Verdict: {verdict}
- Findings: 0 critical, 0 high, 0 medium, 0 low, 0 info

No findings.
"""


def mutate(old: str, new: str, text: str = VALID) -> str:
    assert old in text, old
    return text.replace(old, new, 1)


def test_valid_report() -> None:
    assert validate(VALID) == []


@pytest.mark.parametrize(
    ("coverage", "not_reviewed", "verdict", "valid"),
    [
        ("complete", "none", "no-blocking-findings", True),
        ("incomplete", "assets/logo.bin (binary)", "incomplete", True),
        ("incomplete", "assets/logo.bin (binary)", "no-blocking-findings", False),
        ("complete", "none", "incomplete", False),
        ("complete", "none", "blocking-findings", False),
        ("incomplete", "none", "incomplete", False),
        ("complete", "pyproject.toml", "no-blocking-findings", False),
    ],
)
def test_verdict_and_coverage_without_blocking_findings(
    coverage: str, not_reviewed: str, verdict: str, valid: bool
) -> None:
    text = NO_FINDINGS.format(coverage=coverage, not_reviewed=not_reviewed, verdict=verdict)
    assert (validate(text) == []) is valid, validate(text)


def test_blocking_findings_survive_incomplete_coverage() -> None:
    text = mutate("- Coverage: complete\n- Not reviewed: none", "- Coverage: incomplete\n"
                  "- Not reviewed: data/blob.bin (binary)")  # fmt: skip
    assert validate(text) == []
    downgraded = mutate("- Verdict: blocking-findings", "- Verdict: incomplete", text)
    assert any("must be blocking-findings" in e for e in validate(downgraded))


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("## Review: security-reviewer", "## Review: helper", "unknown agent"),
        ("- Packet: build/review/packet\n", "", "missing header fields"),
        ("- Coverage: complete", "- Coverage: partial", "invalid coverage"),
        ("- Verdict: blocking-findings", "- Verdict: pass", "invalid verdict"),
        ("- Verdict: blocking-findings", "- Verdict: no-blocking-findings", "must be blocking"),
        ("1 high, 1 medium", "1 high, 2 medium", "does not match"),
        ("1 high, 1 medium", "1 high and 1 medium", "invalid findings count"),
        ("- Severity: high", "- Severity: severe", "invalid severity"),
        ("- Category: security", "- Category: style", "invalid category"),
        ("- Verification: Verified", "- Verification: yes", "invalid verification"),
        ("run.py:12-14", "run.py", "invalid location"),
        ("run.py:12-14", "run.py:14-12", "ends before it starts"),
        ("### F-2:", "### F-3:", "out of sequence"),
        ("- Recommendation: Pass an argument list and drop `shell=True`.\n", "", "missing fields"),
        ("## Review:", "# Review:", "missing '## Review"),
    ],
)
def test_invalid_reports(old: str, new: str, message: str) -> None:
    errors = validate(mutate(old, new))
    assert any(message in e for e in errors), errors


def test_several_locations_and_exact_verification() -> None:
    several = mutate("run.py:12-14", "run.py:12-14, src/releasenote/cli.py:3")
    assert validate(several) == []
    bad = mutate("run.py:12-14", "run.py:12-14, somewhere")
    assert any("invalid location 'somewhere'" in e for e in validate(bad))
    commented = mutate("- Verification: Verified", "- Verification: Verified (mostly)")
    assert any("invalid verification" in e for e in validate(commented))


def test_no_findings_line_is_required() -> None:
    text = NO_FINDINGS.format(coverage="complete", not_reviewed="none",
                              verdict="no-blocking-findings")  # fmt: skip
    assert validate(text) == []
    assert any("No findings" in e for e in validate(text.replace("No findings.\n", "")))


def test_report_must_reflect_packet_coverage() -> None:
    packet = {"coverage": "incomplete", "excluded": ["assets/logo.bin", "pyproject.toml"]}
    complete = NO_FINDINGS.format(coverage="complete", not_reviewed="none",
                                  verdict="no-blocking-findings")  # fmt: skip
    errors = validate(complete, packet)
    assert any("packet coverage is incomplete" in e for e in errors)
    partial = NO_FINDINGS.format(coverage="incomplete", not_reviewed="assets/logo.bin",
                                 verdict="incomplete")  # fmt: skip
    assert validate(partial, packet) == [
        "excluded path 'pyproject.toml' missing from 'Not reviewed'"
    ]
    listed = partial.replace("assets/logo.bin", "assets/logo.bin, pyproject.toml")
    assert validate(listed, packet) == []


# --- sanitising and recorded samples ----------------------------------------------------


@pytest.mark.parametrize(
    "raw",
    [
        "C:\\Users\\someone\\AppData\\Local\\Temp\\x\\file.py",
        "/c/Users/someone/project/file.py",
        "/home/someone/project/file.py",
        "mail me at someone@example.invalid",
        "ghp_" + "a" * 36,
        "AKIA" + "B" * 16,
        "-----BEGIN RSA PRIVATE KEY-----",
        "f" * 40,
    ],
)
def test_sanitize_removes_local_and_secret_like_text(raw: str) -> None:
    assert unsanitized(raw)
    assert unsanitized(sanitize(f"before {raw} after")) == []


def test_sanitize_keeps_repository_paths() -> None:
    text = "src/releasenote/run.py:12 and build/review/packet/PACKET.md"
    assert sanitize(text) == text


def recorded_samples() -> list[Path]:
    return sorted(SAMPLES_DIR.glob("*.md")) if SAMPLES_DIR.is_dir() else []


@pytest.mark.parametrize("path", recorded_samples(), ids=lambda p: p.name)
def test_recorded_samples_are_valid_and_sanitized(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    report = text[text.index("## Review: ") :]
    assert validate(report) == [], path.name
    assert unsanitized(text) == [], path.name


REVIEWS_DIRS = {"001": "M7-reviews", "002": "M7-reviews", "003": "M8-reviews", "004": "M9-reviews"}
REVIEWED_CODE = {
    "001": {"src/releasenote/commits.py", "src/releasenote/version.py"},
    "002": {
        "src/releasenote/__main__.py",
        "src/releasenote/cli.py",
        "src/releasenote/messages.py",
        "src/releasenote/rendering.py",
    },
    "003": {
        ".dockerignore",
        ".github/dependabot.yml",
        ".github/workflows/ci.yml",
        "Dockerfile",
        "docker/build-constraints.txt",
        "tests/container/test_image.py",
    },
    "004": {
        ".claude/settings.json",
        ".mcp.example.json",
        "docs/adr/0016-optional-mcp-policy.md",
        "docs/customization.md",
        "docs/mcp.md",
        "docs/security-model.md",
        "docs/verification.md",
        "tests/framework/test_hook_registration.py",
        "tests/framework/test_mcp_policy.py",
        "tests/test_adoption_docs.py",
        "tests/test_claude_settings.py",
        "tests/test_links.py",
    },
}


@pytest.mark.parametrize("spec", REVIEWED_CODE)
@pytest.mark.parametrize("agent", AGENT_NAMES)
def test_spec_review_reports(spec: str, agent: str) -> None:
    """Spec 001 AC-18, Spec 002 AC-15, Spec 003 AC-12, Spec 004 AC-11: one report per subagent,
    valid against its packet manifest, complete and sanitised."""
    path = ROOT / "docs" / "reports" / REVIEWS_DIRS[spec] / f"{spec}-{agent}.md"
    assert path.is_file(), f"missing {path.name}"
    text = path.read_text(encoding="utf-8")
    preamble, report = text.split("## Review: ", 1)
    report = "## Review: " + report
    manifest = re.search(r"^- Packet manifest: (\{.*\})$", preamble, re.M)
    assert manifest, f"{path.name}: no packet manifest line"
    packet = json.loads(manifest.group(1))
    assert packet["coverage"] == "complete" and packet["excluded"] == []
    # abbreviated: sanitize() treats 40 hex characters as a token
    assert re.fullmatch(r"[0-9a-f]{12}", packet["merge_base"]), "manifest has no merge base"
    assert REVIEWED_CODE[spec] <= set(packet["changes"])
    assert validate(report, packet) == [], path.name
    assert report.startswith(f"## Review: {agent}\n")
    assert "- Coverage: complete" in report, path.name
    assert unsanitized(text) == [], path.name


# --- synthetic review samples -------------------------------------------------------------

FIXTURES = ROOT / "tests" / "fixtures" / "agent-samples"
SAMPLE_ROW = re.compile(r"^\| ([DSQ]\d+) \| (\w+) \| .+ \| `(.+)` \|$", re.MULTILINE)
SAMPLE_SECTION = re.compile(r"^## (\S+\.diff) \((\S+)\)$", re.MULTILINE)


def seeded() -> dict[str, list[tuple[str, str, str]]]:
    text = (FIXTURES / "expected.md").read_text(encoding="utf-8")
    sections = SAMPLE_SECTION.split(text)
    return {sections[i]: SAMPLE_ROW.findall(sections[i + 2]) for i in range(1, len(sections), 3)}


def test_every_sample_has_seeded_issues_with_snippets() -> None:
    samples = seeded()
    assert set(samples) == {"defects.diff", "security.diff", "missing-tests.diff"}
    assert {p.name for p in FIXTURES.glob("*.diff")} == set(samples)
    for name, rows in samples.items():
        diff = (FIXTURES / name).read_text(encoding="utf-8")
        assert len(rows) >= 4, name
        for issue, severity, snippet in rows:
            assert severity in ("critical", "high", "medium", "low", "info"), issue
            assert snippet in diff, (name, issue, snippet)
            assert issue not in diff, f"{name} contains the marker {issue}"


def test_samples_contain_no_secret_like_values() -> None:
    for path in FIXTURES.iterdir():
        assert unsanitized(path.read_text(encoding="utf-8")) == [], path.name


@pytest.mark.parametrize("name", ["defects.diff", "security.diff", "missing-tests.diff"])
def test_samples_apply_to_the_current_tree(name: str) -> None:
    """`git apply --check` only checks; it never changes the working tree."""
    result = subprocess.run(  # noqa: S603 - fixed argument list, no shell
        ["git", "apply", "--check", str(FIXTURES / name)],  # noqa: S607 - git from PATH
        cwd=ROOT, capture_output=True, text=True, check=False,
    )  # fmt: skip
    assert result.returncode == 0, result.stderr
