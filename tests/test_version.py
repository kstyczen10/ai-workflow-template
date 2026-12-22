"""Tests for releasenote.version (specs/001-commits-semver).

Each test names the acceptance criteria it covers. Inputs are synthetic.
"""

from __future__ import annotations

import itertools

import pytest

from releasenote.commits import BumpLevel
from releasenote.version import (
    MAX_COMPONENT,
    MAX_LENGTH,
    Version,
    VersionError,
    next_version,
    parse_version,
)

# --- AC-7: valid versions round-trip (REQ-6) -----------------------------------------------

VALID = [
    "0.0.0",
    "1.2.3",
    "10.20.30",
    "1.0.0-alpha",
    "1.0.0-alpha.1",
    "1.0.0-0.3.7",
    "1.0.0-x.7.z.92",
    "1.0.0--",
    "1.0.0-alpha+001",
    "1.0.0+20130313144700",
    "1.0.0-beta+exp.sha.5114f85",
    # the precedence example list of SemVer 2.0.0 rule 11
    "1.0.0-alpha.beta",
    "1.0.0-beta",
    "1.0.0-beta.2",
    "1.0.0-beta.11",
    "1.0.0-rc.1",
    "1.0.0-0A.is.legal",
    "1.0.0+0.build.1-rc.10000aaa-kk-0.1",
]


@pytest.mark.parametrize("text", VALID)
def test_valid_versions_round_trip(text: str) -> None:
    """AC-7."""
    assert str(parse_version(text)) == text


def test_version_fields() -> None:
    """AC-7: fields are parsed as integers and identifier tuples."""
    version = parse_version("1.20.3-rc.1+build.7")
    assert version == Version(1, 20, 3, ("rc", "1"), ("build", "7"))


# --- AC-8: invalid versions (REQ-6) ---------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "",
        "1",
        "1.2",
        "1.2.3.4",
        "01.2.3",
        "1.02.3",
        "1.2.03",
        "-1.2.3",
        "v1.2.3",
        "V1.2.3",
        " 1.2.3",
        "1.2.3 ",
        "1.2.3-",
        "1.2.3-01",
        "1.2.3-a..b",
        "1.2.3-.a",
        "1.2.3-a.",
        "1.2.3-a_b",
        "1.2.3+",
        "1.2.3+a..b",
        "1.2.3+a_b",
        "1.2.3\n",
        "1.2.3\r\n",
        "\n1.2.3",
        "1.2.3\x00",
        "1..3",
        "a.b.c",
        "1.2.3-ü",
        "\uff11.2.3",  # full-width digit one
        "1.\u0662.3",  # Arabic-Indic digit two
        "1\u0662.2.3",  # ASCII digit then Arabic-Indic digit: [0-9], never \d
        "1.2.1\uff11",  # ASCII digit then full-width digit
        "+1.2.3",
        "1.2.-3",
    ],
)
def test_invalid_versions(text: str) -> None:
    """AC-8."""
    with pytest.raises(VersionError):
        parse_version(text)


# --- AC-9: next version (REQ-7) -------------------------------------------------------------


@pytest.mark.parametrize(
    ("current", "level", "expected"),
    [
        ("1.2.3", BumpLevel.MAJOR, "2.0.0"),
        ("1.2.3", BumpLevel.MINOR, "1.3.0"),
        ("1.2.3", BumpLevel.PATCH, "1.2.4"),
        ("1.2.3", BumpLevel.NONE, None),
        ("0.3.1", BumpLevel.MAJOR, "0.4.0"),
        ("0.3.1", BumpLevel.MINOR, "0.4.0"),
        ("0.3.1", BumpLevel.PATCH, "0.3.2"),
        ("0.0.0", BumpLevel.MINOR, "0.1.0"),
        ("0.0.0", BumpLevel.MAJOR, "0.1.0"),
        ("1.2.0-rc.1", BumpLevel.NONE, None),
        ("1.2.0+build.5", BumpLevel.NONE, None),
    ],
)
def test_next_version(current: str, level: BumpLevel, expected: str | None) -> None:
    """AC-9."""
    result = next_version(parse_version(current), level)
    assert (None if result is None else str(result)) == expected


@pytest.mark.parametrize("current", ["1.2.0-rc.1", "1.2.0+build.5", "0.1.0-alpha+x"])
@pytest.mark.parametrize("level", [BumpLevel.PATCH, BumpLevel.MINOR, BumpLevel.MAJOR])
def test_release_bump_from_prerelease_or_build_is_refused(current: str, level: BumpLevel) -> None:
    """AC-9: SemVer defines no bump from a pre-release or build version (ADR-0013)."""
    with pytest.raises(VersionError, match="pre-release or build"):
        next_version(parse_version(current), level)


@pytest.mark.parametrize(
    ("major", "minor", "patch"), list(itertools.product([0, 1], [0, 5], [0, 7]))
)
def test_bump_grid(major: int, minor: int, patch: int) -> None:
    """AC-9: every bump resets the lower parts; 0.y.z treats MAJOR as MINOR."""
    current = Version(major, minor, patch)
    assert next_version(current, BumpLevel.PATCH) == Version(major, minor, patch + 1)
    assert next_version(current, BumpLevel.MINOR) == Version(major, minor + 1, 0)
    expected_major = Version(0, minor + 1, 0) if major == 0 else Version(major + 1, 0, 0)
    assert next_version(current, BumpLevel.MAJOR) == expected_major
    assert next_version(current, BumpLevel.NONE) is None


# --- AC-16: numeric limits (REQ-13) ---------------------------------------------------------


def test_limits_are_explicit() -> None:
    """AC-16."""
    assert MAX_COMPONENT == 999_999_999
    assert MAX_LENGTH == 256


def test_largest_components_parse() -> None:
    """AC-16."""
    text = "999999999.999999999.999999999"
    assert str(parse_version(text)) == text


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("1000000000.0.0", "exceeds"),
        ("0.1000000000.0", "exceeds"),
        ("0.0.1000000000", "exceeds"),
        ("1" * 5000 + ".0.0", "longer than"),
        ("1.0.0-" + "a" * 251, "longer than"),
    ],
)
def test_parse_limits(text: str, reason: str) -> None:
    """AC-16: oversized components and inputs are refused before integer conversion."""
    with pytest.raises(VersionError, match=reason):
        parse_version(text)


def test_length_limit_boundary() -> None:
    """AC-16: 256 characters are accepted, 257 refused."""
    ok = "1.0.0-" + "a" * (MAX_LENGTH - 6)
    assert len(ok) == MAX_LENGTH
    assert str(parse_version(ok)) == ok
    with pytest.raises(VersionError):
        parse_version(ok + "a")


@pytest.mark.parametrize(
    ("current", "level"),
    [
        ("999999999.0.0", BumpLevel.MAJOR),
        ("1.999999999.0", BumpLevel.MINOR),
        ("1.2.999999999", BumpLevel.PATCH),
        ("0.999999999.0", BumpLevel.MAJOR),
    ],
)
def test_increment_limits(current: str, level: BumpLevel) -> None:
    """AC-16: an increment past MAX_COMPONENT is refused."""
    with pytest.raises(VersionError, match="exceed"):
        next_version(parse_version(current), level)


def test_increment_up_to_the_limit_is_allowed() -> None:
    """AC-16: reaching MAX_COMPONENT exactly is allowed."""
    assert next_version(parse_version("1.2.999999998"), BumpLevel.PATCH) == Version(
        1, 2, 999_999_999
    )


# --- AC-10: robustness (REQ-8) --------------------------------------------------------------


def test_robustness() -> None:
    """AC-10: generated inputs give a Version or VersionError, nothing else."""
    inputs = [
        "1" * 10_000,
        "." * 10_000,
        "1." * 5_000,
        "1.2.3-" + "a." * 5_000,
        "1.2.3+" + "-" * 10_000,
        "9" * 5_000 + ".0.0",
        "\x00" * 100,
        "\ud800",
        "1.2.3" + "\u2028",
    ]
    for text in inputs:
        try:
            result = parse_version(text)
        except VersionError:
            continue
        assert isinstance(result, Version)


# --- review follow-ups (M7 Spec 001 reviews, round 1) ---------------------------------------


@pytest.mark.parametrize(
    ("level", "expected"),
    [(0, None), (1, "1.2.4"), (2, "1.3.0"), (3, "2.0.0")],
)
def test_plain_int_levels(level: int, expected: str | None) -> None:
    """AC-9: BumpLevel is an IntEnum; plain ints map to the same levels."""
    result = next_version(Version(1, 2, 3), level)  # type: ignore[arg-type]
    assert (None if result is None else str(result)) == expected


@pytest.mark.parametrize("level", [-1, 4, 99, "MAJOR", None, 2.5])
def test_unknown_level_is_refused(level: object) -> None:
    """AC-9: an unknown level raises VersionError instead of a silent patch bump."""
    with pytest.raises(VersionError, match="unknown bump level"):
        next_version(Version(1, 2, 3), level)  # type: ignore[arg-type]


def test_max_component_is_all_nines() -> None:
    """AC-16: the digit-count guard in parse_version relies on this."""
    assert set(str(MAX_COMPONENT)) == {"9"}


def test_robustness_outcomes() -> None:
    """AC-10: large inputs give the expected reasons."""
    with pytest.raises(VersionError, match="longer than"):
        parse_version("1" * 10_000)
    with pytest.raises(VersionError, match="exceeds"):
        parse_version("9" * 10 + ".0.0")


@pytest.mark.parametrize(
    "current",
    [
        Version(-3, 5, 0),
        Version(1, -1, 0),
        Version(2_000_000_000, 0, 0),
        Version(MAX_COMPONENT + 1, 0, 0),
        Version(0, 0, MAX_COMPONENT + 1),
        Version(1, 2, True),
    ],
)
@pytest.mark.parametrize("level", list(BumpLevel))
def test_directly_built_out_of_range_version_is_refused(current: Version, level: BumpLevel) -> None:
    """AC-16: a Version built without parse_version is checked before any bump."""
    with pytest.raises(VersionError, match="must be integers"):
        next_version(current, level)


def test_directly_built_max_version_is_accepted() -> None:
    """AC-16: MAX_COMPONENT itself is in range."""
    assert next_version(Version(MAX_COMPONENT, 0, 0), BumpLevel.NONE) is None
    assert next_version(Version(1, 0, MAX_COMPONENT), BumpLevel.MINOR) == Version(1, 1, 0)
