"""Checks for the documents that introduce and adapt this template (Spec 004).

They describe the template itself. A project made from it deletes this file first
(docs/customization.md, step 2).
"""

from __future__ import annotations

import fnmatch
import json
import re
import subprocess
from datetime import date
from pathlib import Path

import pytest

from releasenote import __version__

ROOT = Path(__file__).resolve().parents[1]
GUIDE = "docs/customization.md"
# The demo's name, the owner and the template's name.
IDENTITY = re.compile(r"releasenote|krystian|kstyczen|ai[- ]workflow[- ]template", re.I)
SCENARIOS = [f"V-{n}" for n in range(1, 15)]
DATE = r"\d{4}-\d\d-\d\d"
DETAIL = r"[^<>\s][^<>]{4,}"
RESULT = re.compile(
    rf"NOT RUN|(?:PASSED|FAILED) \({DATE}, (?:\d+\.\d+\.\d+|no session), {DETAIL}\)"
    rf"|ACCEPTED LIMIT \([^,<>]+, {DATE}, {DETAIL}\)"
)
GROUPS = {"Package", "Demo", "Docker", "Rules", "Documents", "Samples", "History", "This guide"}
WILDCARDS = {
    "src/releasenote/*",
    "tests/container/*",
    "tests/fixtures/agent-samples/*",
    "specs/0*",
    "docs/adr/*",
    "docs/reports/M*",
}


def read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def section(text: str, title: str) -> str:
    """The text below a `## title` heading, up to the next one."""
    match = re.search(rf"^## {re.escape(title)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert match, f"no section {title!r}"
    return match[1]


# --- quick start (AC-8) -------------------------------------------------------------------


def quick_start_commands(readme: str) -> list[str]:
    """Every command line in the shell blocks of the quick start; joined commands count."""
    fence = r"^[ \t]*(```|~~~)[^\n]*\n(.*?)^[ \t]*\1"
    blocks = re.findall(fence, section(readme, "Quick start"), re.M | re.S)
    lines = [line.strip() for _, block in blocks for line in block.splitlines()]
    joined = [part for line in lines for part in re.split(r"&&|\|\||;", line)]
    return [part.strip() for part in joined if part.strip() and not part.strip().startswith("#")]


def quick_start_problems(readme: str) -> list[str]:
    commands = quick_start_commands(readme)
    clone = re.fullmatch(r"git clone https://github\.com/[\w.-]+/([\w.-]+)\.git", commands[0])
    if not clone:
        return ["the first command is not a clone"]
    expected = [commands[0], f"cd {clone[1]}", "uv run --locked pytest"]
    return [] if commands == expected else [f"commands: {commands}"]


def test_quick_start_goes_from_clone_to_tests_in_three_commands() -> None:
    assert quick_start_problems(read("README.md")) == []


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("git clone ", "gh repo clone "),
        ("\ncd ai-workflow-template\n", "\n"),
        ("\ncd ai-workflow-template\n", "\ncd elsewhere\n"),
        ("\nuv run --locked pytest\n", "\nuv sync --locked\nuv run --locked pytest\n"),
        ("\nuv run --locked pytest\n", "\nuv run --locked ruff check\n"),
    ],
)
def test_wrong_quick_starts_are_reported(old: str, new: str) -> None:
    readme = read("README.md")
    assert old in readme
    assert quick_start_problems(readme.replace(old, new, 1))


def test_quick_start_counter_sees_joined_and_split_commands() -> None:
    text = (
        "## Quick start\n\n```shell\n# note\na && b\nc; d\n```\n\n```powershell title=x\ne\n```\n"
        "```sh-session\nf\n```\n  ```shell\n  g\n  ```\n~~~\nh\n~~~\n## Next\n"
        "```shell\nnot counted\n```\n"
    )
    assert quick_start_commands(text) == ["a", "b", "c", "d", "e", "f", "g", "h"]


# --- inventory of names (AC-5) ------------------------------------------------------------


def repository_files() -> set[str]:
    """Tracked files, and new files so that a gap is found before the commit."""
    result = subprocess.run(
        ["git", "ls-files", "-co", "--exclude-standard", "-z"],  # noqa: S607 - git from PATH
        cwd=ROOT, capture_output=True, check=True,
    )  # fmt: skip
    return {n for n in result.stdout.decode("utf-8").split("\0") if n and (ROOT / n).is_file()}


def files_with_identity(files: set[str]) -> set[str]:
    return {
        name
        for name in files
        if IDENTITY.search(name)
        or IDENTITY.search((ROOT / name).read_text(encoding="utf-8", errors="replace"))
    }


def inventory_rows(guide: str) -> list[tuple[list[str], str, str]]:
    rows = re.findall(
        r"^\| (`.+?) \| (.*?) \| (.*?) \|$", section(guide, "Where the names are"), re.M
    )
    return [(re.findall(r"`([^`]+)`", files), group, action) for files, group, action in rows]


def inventory(guide: str) -> list[str]:
    """The path patterns in the first column of the inventory table."""
    return [pattern for patterns, _, _ in inventory_rows(guide) for pattern in patterns]


def uncovered(names: set[str], patterns: list[str]) -> set[str]:
    return {n for n in names if not any(fnmatch.fnmatchcase(n, p) for p in patterns)}


def test_guide_lists_every_file_with_a_name_to_change() -> None:
    patterns = inventory(read(GUIDE))
    files = repository_files()
    assert uncovered(files_with_identity(files), patterns) == set()
    unused = [p for p in patterns if not any(fnmatch.fnmatchcase(n, p) for n in files)]
    assert unused == [], "patterns without a file"


def command_problems(guide: str) -> list[str]:
    """The commands of the guide repeat names from its table and from this file."""
    demo = next(patterns for patterns, group, _ in inventory_rows(guide) if group == "Demo")
    commands = [c.split()[2:] for c in re.findall(r"^[ \t]*(git rm .+)$", guide, re.M)]
    paths = [[p for p in command if not p.startswith("-")] for command in commands]
    removed = next((c for c in paths if "src/releasenote" in c), [])
    problems = []
    if {p.removesuffix("/*") for p in demo} != set(removed):
        problems.append("the demo command and the table differ")
    problems += [f"no such path: {p}" for c in paths for p in c if not (ROOT / p).exists()]
    if f'git grep -n -i -E "{IDENTITY.pattern}"' not in guide:
        problems.append("the search pattern differs")
    return problems


def test_guide_commands_match_the_table() -> None:
    guide = read(GUIDE)
    assert command_problems(guide) == []
    for old, new in (
        (" tests/test_cli.py tests", " tests"),
        ("git rm -r -q Dockerfile", "git rm -r -q Containerfile"),
        ("krystian|", ""),
    ):
        assert old in guide
        assert command_problems(guide.replace(old, new, 1))


def unclear_actions(rows: list[tuple[list[str], str, str]]) -> list[str]:
    """REQ-5: each row says change, delete or keep; samples and history are kept."""
    return [
        f"{group}: {action}"
        for _, group, action in rows
        if not re.match(
            r"Keep\b" if group in {"Samples", "History"} else r"(Edit|Delete|Rewrite)\b", action
        )
    ]


def test_unclear_actions_are_reported() -> None:
    rows = [(["a"], "Package", "todo"), (["b"], "History", "Edit"), (["c"], "Samples", "Keep")]
    assert unclear_actions(rows) == ["Package: todo", "History: Edit"]


def test_inventory_has_instructions_and_only_approved_wildcards() -> None:
    rows = inventory_rows(read(GUIDE))
    assert {group for _, group, _ in rows} == GROUPS
    assert unclear_actions(rows) == []
    assert {p for p in inventory(read(GUIDE)) if re.search(r"[*?\[]", p)} == WILDCARDS


def test_inventory_check_reports_an_unlisted_file() -> None:
    new = {"scripts/new.py", "docs/new.md", "tests/test_new.py", "tests/framework/test_new.py"}
    assert uncovered({*new, "README.md"}, inventory(read(GUIDE))) == new


# --- permission example (AC-6) ------------------------------------------------------------


def example_rule_problems(guide: str) -> list[str]:
    """The example must allow one exact command, in both shells."""
    blocks = re.findall(r"^```json\n(.*?)^```", guide, re.M | re.S)
    if len(blocks) != 1:
        return [f"{len(blocks)} json blocks"]
    rules = json.loads(blocks[0])
    commands = [re.fullmatch(r"(Bash|PowerShell)\((.+)\)", rule) for rule in rules]
    if [c and c[1] for c in commands] != ["Bash", "PowerShell"]:
        return [f"shells: {rules}"]
    problems = [] if commands[0][2] == commands[1][2] else ["different commands"]
    return problems + [f"wildcard: {rule}" for rule in rules if "*" in rule]


def test_guide_example_rules_are_exact() -> None:
    guide = read(GUIDE)
    assert example_rule_problems(guide) == []
    assert "bypassPermissions" not in guide
    assert "--dangerously" not in guide


@pytest.mark.parametrize(
    "rules",
    [
        '["Bash(python *)", "PowerShell(python *)"]',
        '["Bash(a)"]',
        '["Bash(a)", "PowerShell(b)"]',
        '["Bash", "PowerShell"]',
    ],
)
def test_loose_example_rules_are_reported(rules: str) -> None:
    assert example_rule_problems(f"```json\n{rules}\n```\n")


# --- manual scenarios (AC-9) --------------------------------------------------------------


def valid_result(result: str) -> bool:
    try:
        for day in re.findall(DATE, result):
            date.fromisoformat(day)
    except ValueError:
        return False
    return RESULT.fullmatch(result) is not None


def scenario_problems(text: str) -> list[str]:
    parts = re.split(r"^### (V-\d+): .+\n", text, flags=re.M)
    problems = [] if parts[1::2] == SCENARIOS else [f"scenarios: {parts[1::2]}"]
    for name, body in zip(parts[1::2], parts[2::2], strict=True):
        body = re.split(r"^## ", body, flags=re.M)[0]
        for field in ("Origin", "Needs", "Steps", "Passes when", "Result"):
            if not re.search(rf"^- {field}: \S", body, re.M):
                problems.append(f"{name}: no {field}")
        results = re.findall(r"^- Result: (.+)$", body, re.M)
        if len(results) != 1 or not valid_result(results[0]):
            problems.append(f"{name}: results {results}")
    return problems


def test_every_manual_scenario_has_a_criterion_and_a_result() -> None:
    assert scenario_problems(read("docs/verification.md")) == []


def with_result(result: str) -> str:
    text = re.sub(r"^- Result: .+$", "- Result: NOT RUN", read("docs/verification.md"), flags=re.M)
    return text.replace("- Result: NOT RUN", f"- Result: {result}", 1)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("### V-3: ", "### X-3: "),
        ("- Passes when: ", "- Passes when:\n  "),
        ("- Origin: ", "- From: "),
        ("- Needs: ", "- Need: "),
        ("- Steps: ", "- Step: "),
        ("- Result: ", "- State: "),
    ],
)
def test_incomplete_scenarios_are_reported(old: str, new: str) -> None:
    text = with_result("NOT RUN")
    assert old in text
    assert scenario_problems(text.replace(old, new, 1))


@pytest.mark.parametrize(
    "result",
    [
        "probably fine",
        "PASSED",
        "PASSED (x)",
        "PASSED (2027-13-05, 2.1.353, both files listed)",
        "PASSED (2027-02-31, 2.1.353, both files listed)",
        "PASSED (2027-01-05, 2.1.353, <what you saw>)",
        "PASSED (2027-01-05, 2.1.353, listed)\n- Result: FAILED (2027-01-06, 2.1.353, missing)",
        "FAILED (2027-01-05)",
        "ACCEPTED LIMIT (no date)",
        "ACCEPTED LIMIT (Name, 2027-01-05, )",
    ],
)
def test_incomplete_results_are_reported(result: str) -> None:
    assert scenario_problems(with_result(result))


@pytest.mark.parametrize(
    "result",
    [
        "PASSED (2027-01-05, 2.1.353, both files listed)",
        "PASSED (2027-01-05, no session, tag and digest changed together)",
        "FAILED (2027-01-05, 2.1.353, no prompt was shown)",
        "ACCEPTED LIMIT (First Last, 2027-01-05, no Docker on this machine)",
    ],
)
def test_complete_results_are_accepted(result: str) -> None:
    assert scenario_problems(with_result(result)) == []


# --- release statements (M10) -------------------------------------------------------------


def changelog_problems(changelog: str, version: str) -> list[str]:
    """The newest section has the current version and a real date; no version comes twice."""
    headings = re.findall(r"^## .*$", changelog, re.M)
    if not headings:
        return ["no section"]
    match = re.fullmatch(rf"## \[(\d+\.\d+\.\d+)\] - ({DATE})", headings[0])
    if not match:
        return [f"heading: {headings[0]}"]
    problems = [] if match[1] == version else [f"version {match[1]} instead of {version}"]
    try:
        date.fromisoformat(match[2])
    except ValueError:
        problems.append(f"date {match[2]}")
    if sum(line.startswith(f"## [{match[1]}]") for line in headings) != 1:
        problems.append(f"more than one section for {match[1]}")
    return problems


def test_changelog_starts_with_the_current_version() -> None:
    """Whether the date is the real day of publishing is a manual check (docs/releasing.md)."""
    assert changelog_problems(read("CHANGELOG.md"), __version__) == []


@pytest.mark.parametrize(
    "heading",
    [
        "## [0.2.0] - 2026-12-27",
        "## [1.0.0] - 2026-13-27",
        "## [1.0.0] - 2026-02-31",
        "## [1.0.0]",
        "## 1.0.0 - 2026-12-27",
        "## [Unreleased]\n\n## [1.0.0] - 2026-12-27",
        "## [1.0.0] - 2026-12-27\n\n## [1.0.0] - 2026-12-26",
        "No section",
    ],
)
def test_wrong_changelog_headings_are_reported(heading: str) -> None:
    good = "# Changelog\n\n## [1.0.0] - 2026-12-27\n\n### Added\n\n- a\n"
    assert changelog_problems(good, "1.0.0") == []
    assert changelog_problems(good.replace("## [1.0.0] - 2026-12-27", heading), "1.0.0")


def results(verification: str) -> list[str]:
    return re.findall(r"^- Result: (.+)$", verification, re.M)


def release_problems(verification: str, version: str) -> list[str]:
    """The release rule: from 1.0.0 on, every scenario is passed or accepted by the owner."""
    if int(version.split(".")[0]) < 1:
        return []
    allowed = ("PASSED (", "ACCEPTED LIMIT (")
    return [result for result in results(verification) if not result.startswith(allowed)]


def test_release_has_no_open_scenario() -> None:
    text = read("docs/verification.md")
    assert len(results(text)) == len(SCENARIOS)
    assert release_problems(text, __version__) == []


@pytest.mark.parametrize("result", ["NOT RUN", "FAILED (2027-01-05, 2.1.353, no prompt was shown)"])
def test_open_scenarios_block_a_release(result: str) -> None:
    last = results(read("docs/verification.md"))[-1]
    text = read("docs/verification.md").replace(last, result)
    assert release_problems(text, "1.0.0") == [result]
    assert release_problems(text, "0.9.0") == []


def total_problems(readme: str, verification: str) -> list[str]:
    """The README repeats the totals. Changelog and reports are history and may differ later."""
    found = results(verification)
    passed = sum(result.startswith("PASSED (") for result in found)
    accepted = sum(result.startswith("ACCEPTED LIMIT (") for result in found)
    stated = re.findall(
        r"(\d+) of (\d+) \[manual scenarios\].*?(\d+) (?:is an|are) accepted", readme, re.S
    )
    expected = (str(passed), str(len(found)), str(accepted))
    return [] if stated == [expected] else [f"{stated} instead of {expected}"]


def totals_example(passed: int, total: int, accepted: int) -> str:
    """README text with these totals, independent of the real README."""
    limits = "1 is an accepted limit" if accepted == 1 else f"{accepted} are accepted limits"
    return f"{passed} of {total} [manual scenarios](v.md) passed, and {limits}."


def test_readme_repeats_the_scenario_totals() -> None:
    """The real documents agree; the controls use examples, so they hold for any later totals."""
    assert total_problems(read("README.md"), read("docs/verification.md")) == []
    for passed, accepted in ((12, 2), (13, 1), (14, 0)):
        lines = ["- Result: PASSED (a)"] * passed + ["- Result: ACCEPTED LIMIT (b)"] * accepted
        verification = "\n".join(lines)
        right = totals_example(passed, 14, accepted)
        assert total_problems(right, verification) == []
        assert total_problems(right, verification.replace("PASSED (a)", "NOT RUN", 1))
        assert total_problems(totals_example(passed + 1, 14, accepted), verification)
        assert total_problems(totals_example(passed, 15, accepted), verification)
        assert total_problems(totals_example(passed, 14, accepted + 1), verification)
        assert total_problems("No totals.", verification)


# --- time targets (AC-14) -----------------------------------------------------------------


def seconds(text: str) -> list[float]:
    """Every time in `text`, for example `0.17 to 0.25 s` (the higher value) or `5 min`."""
    times = re.findall(r"([\d.]+) (s|min)\b", text)
    return [float(value) * (60 if unit == "min" else 1) for value, unit in times]


def time_target_problems(targets: list[str], table: str) -> list[str]:
    problems = []
    for target in targets:
        row = re.search(rf"^\| {re.escape(target)} \| (.+?) \| (.+?) \|$", table, re.M | re.I)
        limit = seconds(target)[0]
        measured = seconds(row[1]) if row else []
        if not row or not measured:
            problems.append(f"{target}: no measurement")
            continue
        state = "met" if measured[0] < limit else "**not met**"
        if not row[2].startswith(state):
            problems.append(f"{target}: state should be {state}")
        elif state == "met" and max(measured) >= limit and "exception" not in row[2]:
            problems.append(f"{target}: a measurement above the target is not explained")
    return problems


def nfr_07_targets() -> list[str]:
    row = re.search(r"NFR-07 \|[^|]+\| ([^|]+) \|", read("docs/requirements.md"))
    assert row
    return row[1].strip().split(", ")


def test_time_targets_of_nfr_07_are_compared_with_measurements() -> None:
    targets = nfr_07_targets()
    table = section(read("docs/quality-gates.md"), "Time targets (NFR-07)")
    assert targets == ["Hooks < 2 s", "local full gate < 5 min", "CI < 5 min"]
    assert re.search(r"measurements on \d{4}-\d\d-\d\d", table)
    assert time_target_problems(targets, table) == []


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("| met |", "| **not met** |"),
        ("| 200 s ", "| 301 s "),
        ("| 200 s (median of five runs, 199 to 206 s)", "| slow"),
        ("199 to 206 s", "199 to 306 s"),
        ("| CI < 5 min |", "| CI |"),
        ("| met, with an exception accepted at H3 of M8 |", "| met |"),
    ],
)
def test_wrong_time_statements_are_reported(old: str, new: str) -> None:
    table = section(read("docs/quality-gates.md"), "Time targets (NFR-07)")
    assert old in table
    assert time_target_problems(nfr_07_targets(), table.replace(old, new, 1))
