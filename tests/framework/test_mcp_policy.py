"""MCP stays an inactive example (Spec 004, ADR-0016).

These tests read files only; they never start or contact an MCP server. A project that
decides to use MCP changes `test_no_project_server` on purpose, see docs/mcp.md. `EXAMPLE`
changes only together with the example file.
"""

from __future__ import annotations

import copy
import json
import re
import subprocess
from collections.abc import Iterable
from pathlib import Path, PurePosixPath

import pytest

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE_NAME = ".mcp.example.json"
MCP_DOC = ROOT / "docs" / "mcp.md"
EXAMPLE = {
    "mcpServers": {
        "microsoft-learn": {"type": "http", "url": "https://learn.microsoft.com/api/mcp"}
    }
}
APPROVING_KEYS = ("enableAllProjectMcpServers", "enabledMcpjsonServers")
ENVIRONMENT_REFERENCE = r"(Bearer )?\$\{[A-Z_]+\}"
JSON_BLOCK = re.compile(r"^[ \t]*```json\n(.*?)^[ \t]*```", re.M | re.S)


def example_problems(data: dict) -> list[str]:
    """Why `data` is not a harmless example: one https server without credentials or program."""
    problems = []
    if set(data) != {"mcpServers"}:
        problems.append(f"top-level keys: {sorted(data)}")
    servers = data.get("mcpServers", {})
    if len(servers) != 1:
        problems.append(f"{len(servers)} servers")
    for name, server in servers.items():
        if set(server) != {"type", "url"}:
            problems.append(f"{name}: keys {sorted(server)}")
        if server.get("type") != "http":
            problems.append(f"{name}: type {server.get('type')}")
        if not re.fullmatch(r"https://[a-z0-9.-]+/[a-z/]*", server.get("url", "")):
            problems.append(f"{name}: url is not plain https")
    return problems


def approval_problems(settings: dict) -> list[str]:
    """Settings that approve a project server or allow an MCP tool."""
    problems = [key for key in APPROVING_KEYS if key in settings]
    allow = settings.get("permissions", {}).get("allow", [])
    return problems + [rule for rule in allow if rule.startswith("mcp__")]


def frontmatter_problems(text: str) -> list[str]:
    """MCP servers in the frontmatter of an agent or skill, in any YAML spelling."""
    header = re.match(r"---[ \t]*\n(.*?)^---[ \t]*$", text, re.M | re.S)
    if not header:
        return ["no frontmatter found"]
    return re.findall(r"^.*\bmcpServers\b.*$", header[1], re.M)


def active_configurations(paths: Iterable[str]) -> list[str]:
    """Paths of active MCP configurations, at any depth and in any letter case."""
    return sorted(p for p in paths if PurePosixPath(p).name.lower() == ".mcp.json")


def unexpected_settings(paths: Iterable[str]) -> list[str]:
    """Committed Claude Code settings other than the one that the tests check."""
    found = [PurePosixPath(p) for p in paths]
    settings = [p for p in found if re.search(r"(^|/)\.claude/settings[^/]*\.json$", str(p), re.I)]
    return sorted(str(p) for p in settings if str(p) != ".claude/settings.json")


def agent_and_skill_files(paths: Iterable[str]) -> list[str]:
    pattern = re.compile(r"(^|/)\.claude/(agents/.+\.md|skills/(.+/)?SKILL\.md)$", re.I)
    return sorted(p for p in paths if pattern.search(p))


def git_files(*options: str) -> list[str]:
    result = subprocess.run(  # noqa: S603 - fixed argument list, no shell
        ["git", "ls-files", "-z", *options],  # noqa: S607 - git from PATH
        cwd=ROOT, capture_output=True, check=True,
    )  # fmt: skip
    return [name for name in result.stdout.decode("utf-8").split("\0") if name]


def document_problems(text: str) -> list[str]:
    """Commands that start or register more than the example, and unsafe JSON blocks."""
    text = re.sub(r"[\\`]\n[ \t]*(?=--)", " ", text)  # commands continued on the next line
    problems = re.findall(r"^[^`\n]*\bclaude mcp add.*$", text, re.M)
    for command in re.findall(r"^[^`\n]*\bclaude [^`\n]*--mcp-config.*$", text, re.M):
        if command.split("--mcp-config", 1)[1].split() != [EXAMPLE_NAME]:
            problems.append(f"not only the example: {command}")
        for option in ("--strict-mcp-config", "--permission-mode default"):
            if option not in command:
                problems.append(f"no {option}: {command}")
    for block in JSON_BLOCK.findall(text):
        for name, server in json.loads(block)["mcpServers"].items():
            values = server.get("headers", {}).values()
            problems += [
                f"{name}: literal value"
                for v in values
                if not re.fullmatch(ENVIRONMENT_REFERENCE, v)
            ]
            if server.get("type") != "http":
                problems.append(f"{name}: type")
            problems += [f"{name}: {key}" for key in set(server) - {"type", "url", "headers"}]
            if not re.fullmatch(r"https://[^?@]+", server.get("url", "")):
                problems.append(f"{name}: no https address, or credentials possible in it")
    return problems


# --- the repository -----------------------------------------------------------------------


def test_example_is_the_approved_server_only() -> None:
    data = json.loads((ROOT / EXAMPLE_NAME).read_text(encoding="utf-8"))
    assert example_problems(data) == []
    assert data == EXAMPLE


def test_no_project_server() -> None:
    listed = git_files("-co", "--exclude-standard")
    # Tracked and new files at any depth; in the root also files that Git ignores.
    found = active_configurations([*listed, *(p.name for p in ROOT.iterdir())])
    assert found == [], "an active MCP configuration exists, see docs/mcp.md"


def test_committed_settings_approve_no_server() -> None:
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert approval_problems(settings) == []
    assert unexpected_settings(git_files()) == []


def test_agents_and_skills_configure_no_server() -> None:
    files = agent_and_skill_files(git_files("-co", "--exclude-standard"))
    assert len(files) >= 6
    for name in files:
        text = (ROOT / name).read_text(encoding="utf-8")
        assert frontmatter_problems(text) == [], name


def test_document_explains_data_and_trust_before_the_first_start() -> None:
    text = MCP_DOC.read_text(encoding="utf-8")
    data, trust, terms = (
        text.index(f"\n## {title}\n")
        for title in ("What leaves your machine", "Trust boundaries", "Terms of the example server")
    )
    assert data < trust < terms < text.index("--mcp-config")
    assert re.search(r"commercial", text[terms : text.index("--mcp-config")])


def test_document_commands_and_json_are_valid() -> None:
    text = MCP_DOC.read_text(encoding="utf-8")
    assert re.search(r"^claude .*--mcp-config", text, re.M)
    assert JSON_BLOCK.search(text)
    assert document_problems(text) == []


# --- controls: each check can fail --------------------------------------------------------


def changed(**fields: object) -> dict:
    data = copy.deepcopy(EXAMPLE)
    data["mcpServers"]["microsoft-learn"].update(fields)
    return data


@pytest.mark.parametrize(
    "data",
    [
        changed(headers={"Authorization": "Bearer ${TOKEN}"}),
        changed(headersHelper="print-headers"),
        changed(oauth={"clientId": "x"}),
        changed(env={"A": "b"}),
        changed(command="npx", args=["-y", "some-server"]),
        changed(type="stdio"),
        changed(type="sse"),
        changed(url="http://learn.microsoft.com/api/mcp"),
        changed(url="https://user:pass@example.com/mcp"),
        changed(url="https://example.com/mcp?key=x"),
        {**EXAMPLE, "enableAllProjectMcpServers": True},
        {"mcpServers": {}},
        {"mcpServers": {**EXAMPLE["mcpServers"], "b": {"type": "http", "url": "https://b.test/"}}},
    ],
    ids=lambda d: json.dumps(d)[:60],
)
def test_unsafe_example_is_rejected(data: dict) -> None:
    assert example_problems(data)


@pytest.mark.parametrize(
    "settings",
    [
        {"enableAllProjectMcpServers": True},
        {"enabledMcpjsonServers": ["microsoft-learn"]},
        {"permissions": {"allow": ["mcp__microsoft-learn__microsoft_docs_search"]}},
        {"permissions": {"allow": ["mcp__*"]}},
    ],
)
def test_approving_settings_are_rejected(settings: dict) -> None:
    assert approval_problems(settings)


@pytest.mark.parametrize(
    "text",
    [
        "---\nname: x\nmcpServers:\n  - docs\n---\nText\n",
        '---\nname: x\n"mcpServers": [docs]\n---\n',
        "---\nname: x\n'mcpServers':\n  - docs\n---  \nText\n",
        "---\nextra: {mcpServers: [docs]}\n---",
        "---\nname: x\n",
        "no frontmatter\n",
    ],
)
def test_agent_with_a_server_or_without_frontmatter_is_rejected(text: str) -> None:
    assert frontmatter_problems(text)


def test_agent_that_only_mentions_servers_is_accepted() -> None:
    assert frontmatter_problems("---\nname: x\n---\nmcpServers: only text\n") == []


def test_active_configurations_are_found_at_any_depth() -> None:
    active = [".mcp.json", "a/.mcp.json", "a/b/.MCP.json"]
    assert active_configurations([EXAMPLE_NAME, "a/x.mcp.json", "mcp.json", *active]) == active


def test_other_committed_settings_are_found() -> None:
    other = [".claude/Settings.local.json", "a/.claude/settings.json"]
    assert unexpected_settings([".claude/settings.json", "a/settings.json", *other]) == other


def test_agents_and_skills_are_found_at_any_depth() -> None:
    files = [".claude/agents/a.md", "sub/.claude/agents/b/c.md", "sub/.claude/skills/d/SKILL.md"]
    assert agent_and_skill_files([*files, "docs/agents.md", ".claude/skills/d/x.md"]) == files


COMMAND = f"claude --permission-mode default --strict-mcp-config --mcp-config {EXAMPLE_NAME}"


def json_block(**fields: object) -> str:
    server = {"type": "http", "url": "https://example.com/mcp", **fields}
    return "```json\n" + json.dumps({"mcpServers": {"a": server}}) + "\n```\n"


@pytest.mark.parametrize(
    "text",
    [
        COMMAND + " other.json",
        "  $ " + COMMAND.replace(EXAMPLE_NAME, "other.json"),
        COMMAND.replace("--strict-mcp-config ", ""),
        COMMAND.replace("--permission-mode default ", ""),
        json_block(headers={"Authorization": "Bearer dummy"}),
        json_block(env={"TOKEN": "dummy"}),
        json_block(command="tool", args=["--token", "dummy"]),
        json_block(url="https://example.com/mcp?token=dummy"),
        json_block(url="http://example.com/mcp"),
        json_block(oauth={"clientSecret": "dummy"}),
        json_block(headersHelper="tool"),
        json_block(type="stdio"),
        json_block(type=None),
        "claude \\\n  --mcp-config other.json",
        "claude `\n  --mcp-config other.json",
        "NAME=x claude --mcp-config other.json",
        "  " + json_block(headers={"Authorization": "dummy"}).replace("\n", "\n  "),
        "claude mcp add --transport http x https://example.com/mcp",
        "claude mcp add-json x '{}'",
    ],
)
def test_document_problems_are_reported(text: str) -> None:
    assert document_problems(text)
    good = json_block(headers={"Authorization": "Bearer ${MY_TOKEN}"})
    assert document_problems(f"{COMMAND}\n{good}") == []
