"""Enforce line and branch coverage separately from a coverage.py JSON report.

Spec 001 (`specs/001-commits-semver/`, REQ-9, AC-12). `pytest --cov` writes
`build/coverage.json`; this script checks line coverage
(`covered_lines / num_statements`) and branch coverage
(`covered_branches / num_branches`, 100% when there are no branches) against
separate thresholds:

    uv run --locked python -I scripts/check_coverage.py [build/coverage.json]
        [--line 90] [--branch 90]

Exit codes: 0 both thresholds met, 1 a threshold is not met, 2 the report is
missing, malformed or inconsistent (it is never treated as a pass). Standard
library only; reads one file and prints one line.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DEFAULT_REPORT = Path("build") / "coverage.json"
MAX_COUNT = 10**12  # far above any real project; keeps every ratio a finite float
KEYS = (
    "covered_lines",
    "num_statements",
    "missing_lines",
    "covered_branches",
    "num_branches",
    "missing_branches",
)


class ReportError(Exception):
    """The report cannot be trusted."""


def totals(data: object) -> dict[str, int]:
    """Validated integer totals, or ReportError."""
    if not isinstance(data, dict):
        raise ReportError("the top level is not a JSON object")
    meta = data.get("meta")
    if not isinstance(meta, dict) or meta.get("branch_coverage") is not True:
        raise ReportError("branch coverage was not measured (meta.branch_coverage)")
    raw = data.get("totals")
    if not isinstance(raw, dict):
        raise ReportError("'totals' is missing or not an object")
    values: dict[str, int] = {}
    for key in KEYS:
        value = raw.get(key)
        if type(value) is not int or value < 0:  # bool is not accepted
            raise ReportError(f"totals.{key} is missing or not a non-negative integer")
        if value > MAX_COUNT:
            raise ReportError(f"totals.{key} is larger than {MAX_COUNT}")
        values[key] = value
    for covered, total, missing in (
        ("covered_lines", "num_statements", "missing_lines"),
        ("covered_branches", "num_branches", "missing_branches"),
    ):
        # with non-negative values, this also rules out covered > total
        if values[covered] + values[missing] != values[total]:
            raise ReportError(f"totals.{covered}, {missing} and {total} are inconsistent")
    if values["num_statements"] == 0:
        raise ReportError("no statements were measured")
    percent = raw.get("percent_covered")
    # NaN fails both comparisons; an int is compared without float conversion
    if type(percent) not in (int, float) or not 0 <= percent <= 100:
        raise ReportError("totals.percent_covered is missing or not a number from 0 to 100")
    measured = values["covered_lines"] + values["covered_branches"]
    possible = values["num_statements"] + values["num_branches"]
    if abs(100.0 * measured / possible - percent) > 0.01:
        raise ReportError("totals.percent_covered does not match the counts")
    return values


def check(path: Path, line_min: float = 90.0, branch_min: float = 90.0) -> tuple[int, str]:
    """Return (exit code, message) for the report at path."""
    if not (0 <= line_min <= 100 and 0 <= branch_min <= 100):
        return 2, "coverage threshold must be between 0 and 100"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        return 2, f"cannot read coverage report {path}: {exc.strerror or exc}"
    except (ValueError, RecursionError) as exc:  # includes JSONDecodeError, UnicodeDecodeError
        return 2, f"coverage report invalid: not valid JSON ({exc})"
    try:
        values = totals(data)
    except ReportError as exc:
        return 2, f"coverage report invalid: {exc}"
    line = 100.0 * values["covered_lines"] / values["num_statements"]
    branches = values["num_branches"]
    branch = 100.0 * values["covered_branches"] / branches if branches else 100.0
    problems = [
        f"{name} coverage {value:.2f}% is below {minimum:g}%"
        for name, value, minimum in (("line", line, line_min), ("branch", branch, branch_min))
        if value < minimum
    ]
    summary = f"line coverage {line:.2f}%, branch coverage {branch:.2f}%"
    if problems:
        return 1, f"{summary}: FAILED: " + "; ".join(problems)
    return 0, f"{summary}: OK (minimum line {line_min:g}%, branch {branch_min:g}%)"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check line and branch coverage separately.")
    parser.add_argument("report", nargs="?", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--line", type=float, default=90.0)
    parser.add_argument("--branch", type=float, default=90.0)
    args = parser.parse_args(argv)
    code, message = check(args.report, args.line, args.branch)
    print(message, file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main())
