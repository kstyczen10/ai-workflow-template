"""Tests for scripts/check_coverage.py (Spec 001, AC-12, REQ-9).

Synthetic coverage.py JSON reports (format 3) check the separate line and branch
thresholds and the rejection of missing, malformed or inconsistent data.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import ROOT

SCRIPT = ROOT / "scripts" / "check_coverage.py"
spec = importlib.util.spec_from_file_location("check_coverage", SCRIPT)
check_coverage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_coverage)


def report(lines: tuple[int, int], branches: tuple[int, int]) -> dict:
    """A consistent report with (covered, total) lines and branches."""
    covered_lines, statements = lines
    covered_branches, num_branches = branches
    percent = 100.0 * (covered_lines + covered_branches) / (statements + num_branches)
    return {
        "meta": {"format": 3, "version": "7.18.0", "branch_coverage": True},
        "totals": {
            "covered_lines": covered_lines,
            "num_statements": statements,
            "missing_lines": statements - covered_lines,
            "num_branches": num_branches,
            "covered_branches": covered_branches,
            "missing_branches": num_branches - covered_branches,
            "percent_covered": percent,
        },
    }


def run(tmp_path: Path, data: object, *args: str, raw: str | None = None) -> tuple[int, str]:
    path = tmp_path / "coverage.json"
    path.write_text(raw if raw is not None else json.dumps(data), encoding="utf-8")
    code, message = check_coverage.check(path, *(float(a) for a in args) if args else ())
    return code, message


@pytest.mark.parametrize(
    ("lines", "branches", "expected"),
    [
        ((95, 100), (85, 100), 1),  # line 95%, branch 85%: fails
        ((85, 100), (95, 100), 1),  # line 85%, branch 95%: fails
        ((90, 100), (90, 100), 0),  # both exactly 90%: passes
        ((100, 100), (0, 0), 0),  # no branches counts as 100%
        ((89, 100), (100, 100), 1),
        ((899, 1000), (100, 100), 1),  # 89.9% is below 90
        ((0, 100), (0, 100), 1),  # 0% is a valid report below the threshold
    ],
)
def test_thresholds_are_separate(tmp_path: Path, lines, branches, expected: int) -> None:
    """AC-12: line and branch coverage are each checked against 90%."""
    code, message = run(tmp_path, report(lines, branches))
    assert code == expected, message
    assert "line" in message and "branch" in message


def test_combined_figure_alone_does_not_pass(tmp_path: Path) -> None:
    """AC-12: 96% combined with 80% branch coverage still fails."""
    data = report((100, 100), (20, 25))  # combined 96%, branch 80%
    code, message = run(tmp_path, data)
    assert code == 1 and "branch coverage 80.00% is below 90" in message


def test_integer_percent_is_accepted(tmp_path: Path) -> None:
    """AC-12: a consistent whole-number percent is valid data."""
    data = report((100, 100), (100, 100))
    data["totals"]["percent_covered"] = 100
    code, message = run(tmp_path, data)
    assert code == 0, message


def test_custom_thresholds(tmp_path: Path) -> None:
    code, _ = run(tmp_path, report((95, 100), (95, 100)), "96", "90")
    assert code == 1
    code, _ = run(tmp_path, report((95, 100), (95, 100)), "95", "95")
    assert code == 0


def test_missing_file(tmp_path: Path) -> None:
    """AC-12: a missing report is an error (exit 2)."""
    code, message = check_coverage.check(tmp_path / "absent.json")
    assert code == 2 and "cannot read" in message


def mutated(change) -> dict:
    data = copy.deepcopy(report((95, 100), (95, 100)))
    change(data)
    return data


BAD = {
    "invalid JSON": (None, "{not json"),
    "not an object": ([1, 2], None),
    "no totals": (mutated(lambda d: d.pop("totals")), None),
    "totals not an object": (mutated(lambda d: d.__setitem__("totals", [])), None),
    "missing key": (mutated(lambda d: d["totals"].pop("covered_branches")), None),
    "string value": (mutated(lambda d: d["totals"].__setitem__("covered_lines", "95")), None),
    "float value": (mutated(lambda d: d["totals"].__setitem__("covered_lines", 95.0)), None),
    "boolean value": (mutated(lambda d: d["totals"].__setitem__("num_branches", True)), None),
    "negative value": (mutated(lambda d: d["totals"].__setitem__("missing_lines", -1)), None),
    "covered above total": (
        mutated(lambda d: d["totals"].update(covered_lines=101, missing_lines=0)),
        None,
    ),
    "covered plus missing mismatch": (
        mutated(lambda d: d["totals"].__setitem__("missing_branches", 4)),
        None,
    ),
    "branch coverage off": (
        mutated(lambda d: d["meta"].__setitem__("branch_coverage", False)),
        None,
    ),
    "no meta": (mutated(lambda d: d.pop("meta")), None),
    "percent mismatch": (
        mutated(lambda d: d["totals"].__setitem__("percent_covered", 99.0)),
        None,
    ),
    "percent not a number": (
        mutated(lambda d: d["totals"].__setitem__("percent_covered", "95")),
        None,
    ),
}


def zero_statements() -> dict:
    data = report((1, 1), (0, 0))
    data["totals"].update(covered_lines=0, num_statements=0, missing_lines=0, percent_covered=100.0)
    return data


BAD["zero statements"] = (zero_statements(), None)


def boolean_but_consistent() -> dict:
    """True == 1 keeps every sum consistent, so only the type check rejects it."""
    data = report((95, 100), (1, 1))
    data["totals"]["covered_branches"] = True
    return data


BAD["boolean but consistent"] = (boolean_but_consistent(), None)
# json.loads raises a plain ValueError above the int digit limit, RecursionError when deep
BAD["integer above the digit limit"] = (None, '{"totals": {"covered_lines": ' + "1" * 5000 + "}}")


def huge_counts() -> dict:
    """Consistent counts too large for a float (report() itself would overflow)."""
    data = report((95, 100), (0, 0))
    big = 10**400
    data["totals"].update(covered_lines=big, num_statements=big, missing_lines=0)
    return data


BAD["count too large for a float"] = (huge_counts(), None)
BAD["count just above the bound"] = (report((10**12 + 1, 10**12 + 1), (0, 0)), None)
BAD["percent boolean"] = (mutated(lambda d: d["totals"].__setitem__("percent_covered", True)), None)
BAD["percent too large for a float"] = (
    mutated(lambda d: d["totals"].__setitem__("percent_covered", 10**400)),
    None,
)
BAD["percent above 100"] = (
    mutated(lambda d: d["totals"].__setitem__("percent_covered", 100.5)),
    None,
)
BAD["percent negative"] = (mutated(lambda d: d["totals"].__setitem__("percent_covered", -1)), None)
BAD["deeply nested"] = (None, "[" * 100_000 + "]" * 100_000)


NOT_JSON = "not valid JSON"
NOT_INT = "not a non-negative integer"
INCONSISTENT = "are inconsistent"
NO_BRANCH = "branch coverage was not measured"
REASONS = {
    "invalid JSON": NOT_JSON,
    "integer above the digit limit": NOT_JSON,
    "deeply nested": NOT_JSON,
    "not an object": "not a JSON object",
    "no totals": "'totals' is missing",
    "totals not an object": "'totals' is missing",
    "missing key": "totals.covered_branches is missing",
    "string value": NOT_INT,
    "float value": NOT_INT,
    "boolean value": NOT_INT,
    "boolean but consistent": NOT_INT,
    "negative value": NOT_INT,
    "covered above total": INCONSISTENT,
    "covered plus missing mismatch": INCONSISTENT,
    "branch coverage off": NO_BRANCH,
    "no meta": NO_BRANCH,
    "percent mismatch": "does not match the counts",
    "percent not a number": "not a number",
    "zero statements": "no statements",
    "percent boolean": "not a number",
    "percent too large for a float": "not a number from 0 to 100",
    "percent above 100": "not a number from 0 to 100",
    "percent negative": "not a number from 0 to 100",
    "count too large for a float": "is larger than",
    "count just above the bound": "is larger than",
}


def test_count_at_the_bound_is_accepted(tmp_path: Path) -> None:
    code, message = run(tmp_path, report((10**12, 10**12), (10**12, 10**12)))
    assert code == 0, message


def test_every_bad_case_has_a_reason() -> None:
    assert set(REASONS) == set(BAD)


@pytest.mark.parametrize("case", sorted(BAD))
def test_malformed_or_inconsistent_data_is_rejected(tmp_path: Path, case: str) -> None:
    """AC-12: malformed, inconsistent or missing data gives exit 2 and names the rule."""
    data, raw = BAD[case]
    code, message = run(tmp_path, data, raw=raw)
    assert code == 2, (case, message)
    assert message.startswith("coverage report invalid: "), message
    assert REASONS[case] in message, (case, message)


def test_non_utf8_report(tmp_path: Path) -> None:
    path = tmp_path / "coverage.json"
    path.write_bytes(b"\xff\xfe")
    code, message = check_coverage.check(path)
    assert code == 2 and NOT_JSON in message


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
def test_non_finite_percent(tmp_path: Path, value: str) -> None:
    raw = json.dumps(report((95, 100), (95, 100))).replace("95.0", value)
    assert value in raw
    code, message = run(tmp_path, None, raw=raw)
    assert code == 2 and "not a number" in message


def test_coverage_py_format_is_accepted(tmp_path: Path) -> None:
    """AC-12: every key of a real coverage.py 7.18 format-3 report, as written by pytest-cov."""
    data = {
        "meta": {
            "format": 3, "version": "7.18.0", "timestamp": "2026-12-22T00:18:36.478021",
            "branch_coverage": True, "show_contexts": False,
        },
        "files": {},
        "totals": {
            "covered_lines": 189, "num_statements": 189, "percent_covered": 100.0,
            "percent_covered_display": "100", "missing_lines": 0, "excluded_lines": 0,
            "percent_statements_covered": 100.0, "percent_statements_covered_display": "100",
            "num_branches": 78, "num_partial_branches": 0, "covered_branches": 78,
            "missing_branches": 0, "percent_branches_covered": 100.0,
            "percent_branches_covered_display": "100",
        },
    }  # fmt: skip
    code, message = run(tmp_path, data)
    assert code == 0, message


@pytest.mark.parametrize(
    ("line", "branch"), [("101", "90"), ("-1", "90"), ("90", "101"), ("90", "-1")]
)
def test_thresholds_outside_0_to_100_are_rejected(tmp_path: Path, line: str, branch: str) -> None:
    code, message = run(tmp_path, report((95, 100), (95, 100)), line, branch)
    assert code == 2 and "threshold" in message


def test_cli_flags_and_streams(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """AC-12: --line/--branch as CI uses them; OK goes to stdout, failures to stderr."""
    path = tmp_path / "coverage.json"
    path.write_text(json.dumps(report((95, 100), (95, 100))), encoding="utf-8")
    assert check_coverage.main([str(path), "--line", "95", "--branch", "95"]) == 0
    out, err = capsys.readouterr()
    assert "OK" in out and err == ""
    assert check_coverage.main([str(path), "--line", "90", "--branch", "96"]) == 1
    out, err = capsys.readouterr()
    assert out == "" and "branch coverage 95.00% is below 96%" in err


def test_script_end_to_end(tmp_path: Path) -> None:
    """AC-12: the script runs on its own and prints both figures."""
    path = tmp_path / "coverage.json"
    path.write_text(json.dumps(report((95, 100), (85, 100))), encoding="utf-8")
    result = subprocess.run(  # noqa: S603 - fixed argument list, no shell
        [sys.executable, "-I", str(SCRIPT), str(path)],
        capture_output=True, text=True, check=False,
    )  # fmt: skip
    assert result.returncode == 1
    assert "line coverage 95.00%" in result.stdout + result.stderr
    assert "branch coverage 85.00% is below 90" in result.stdout + result.stderr


@pytest.mark.parametrize(
    ("lines", "branches", "line_min", "branch_min"),
    [((95, 100), (100, 100), "0", "100"), ((100, 100), (0, 10), "100", "0")],
)
def test_threshold_bounds_are_inclusive(
    tmp_path: Path, lines, branches, line_min, branch_min
) -> None:
    code, message = run(tmp_path, report(lines, branches), line_min, branch_min)
    assert code == 0, message


@pytest.mark.parametrize(("offset", "expected"), [(0.005, 0), (0.02, 2)])
def test_percent_tolerance(tmp_path: Path, offset: float, expected: int) -> None:
    data = report((95, 100), (95, 100))
    data["totals"]["percent_covered"] += offset
    code, message = run(tmp_path, data)
    assert code == expected, message
    if expected:
        assert "does not match the counts" in message
