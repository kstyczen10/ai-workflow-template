"""The tools that build this project are pinned with hashes (ADR-0018).

Nothing here depends on the project's name, its version or Docker. uv itself compares
`pyproject.toml` with `uv.lock` (`uv lock --check`) and the hashes with the downloads.
"""

from __future__ import annotations

import re
import tomllib
from collections import Counter
from pathlib import Path

import pytest
from packaging.requirements import Requirement  # a dependency of pytest

ROOT = Path(__file__).resolve().parents[1]
PIN = re.compile(r"([a-z0-9-]+)==([0-9][0-9.]*)")
HASH = re.compile(r"sha256:[0-9a-f]{64}")
# Hatchling, its dependencies, and `editables`, which it needs for an editable installation.
# uv accepts a missing pin silently. How to change this list: docs/quality-gates.md, "Build tools".
BUILD_TOOLS = {
    "editables",
    "hatchling",
    "packaging",
    "pathspec",
    "pluggy",
    "tomlkit",
    "trove-classifiers",
}


def pin_problems(pyproject: dict) -> list[str]:
    """Everything that would let an unknown build tool run."""
    problems, versions = [], {}
    entries = pyproject.get("tool", {}).get("uv", {}).get("build-constraint-dependencies", [])
    names = Counter()
    for entry in entries:
        if not isinstance(entry, dict):
            problems.append(f"no hash: {entry}")
            continue
        pin = PIN.fullmatch(entry.get("requirement", ""))
        if not pin:
            problems.append(f"no exact version: {entry.get('requirement')}")
            continue
        names[pin[1]] += 1
        versions[pin[1]] = pin[2]
        hashes = entry.get("hashes", [])
        if not hashes or not all(HASH.fullmatch(value) for value in hashes):
            problems.append(f"no valid hash: {pin[1]}")
    problems += [f"pinned twice: {name}" for name, count in names.items() if count > 1]
    problems += [f"not pinned: {name}" for name in sorted(BUILD_TOOLS - set(names))]
    problems += [f"unexpected: {name}" for name in sorted(set(names) - BUILD_TOOLS)]
    for text in pyproject["build-system"]["requires"]:
        requirement = Requirement(text)
        if requirement.name not in versions:
            problems.append(f"build requirement without a pin: {text}")
        elif versions[requirement.name] not in requirement.specifier:
            problems.append(f"pin does not fit: {text}")
    return problems


def pyproject_text() -> str:
    return (ROOT / "pyproject.toml").read_text(encoding="utf-8")


def test_build_tools_are_pinned_with_hashes() -> None:
    assert pin_problems(tomllib.loads(pyproject_text())) == []


def example(
    *, drop: str = "", requires: str = "hatchling>=1.0", **changes: object
) -> dict[str, dict]:
    """A valid configuration; `changes` replace keys of the entry for hatchling."""
    entries = [
        {"requirement": f"{name}==1.2.3", "hashes": ["sha256:" + "0" * 64]}
        for name in sorted(BUILD_TOOLS)
        if name != drop
    ]
    for entry in entries:
        if entry["requirement"].startswith("hatchling=="):
            entry.update(changes)
    return {
        "build-system": {"requires": [requires]},
        "tool": {"uv": {"build-constraint-dependencies": entries}},
    }


def test_a_complete_example_has_no_problem() -> None:
    assert pin_problems(example()) == []


@pytest.mark.parametrize(
    ("pyproject", "problem"),
    [
        (example(drop="editables"), "not pinned: editables"),
        (example(drop="pathspec"), "not pinned: pathspec"),
        (example(hashes=[]), "no valid hash: hatchling"),
        (example(hashes=["sha256:" + "0" * 63]), "no valid hash: hatchling"),
        (example(hashes=["md5:" + "0" * 32]), "no valid hash: hatchling"),
        (example(requirement="hatchling>=1.2.3"), "no exact version: hatchling>=1.2.3"),
        (example(requirement="hatchling==1.*"), "no exact version: hatchling==1.*"),
        (example(requirement="pluggy==1.2.3"), "pinned twice: pluggy"),
        (example(requirement="other==1.2.3"), "unexpected: other"),
        (example(requires="hatchling>=1.2.4"), "pin does not fit: hatchling>=1.2.4"),
        (example(requires="other-backend"), "build requirement without a pin: other-backend"),
    ],
)
def test_loose_pins_are_reported(pyproject: dict, problem: str) -> None:
    assert problem in pin_problems(pyproject)


def test_pins_without_a_hash_and_no_pins_are_reported() -> None:
    loose = {
        "build-system": {"requires": ["hatchling"]},
        "tool": {"uv": {"build-constraint-dependencies": ["hatchling==1.2.3"]}},
    }
    assert "no hash: hatchling==1.2.3" in pin_problems(loose)
    assert "not pinned: hatchling" in pin_problems({"build-system": {"requires": ["hatchling"]}})
