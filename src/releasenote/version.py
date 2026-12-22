"""Parse, format and bump Semantic Versioning 2.0.0 versions.

Specification: https://semver.org/spec/v2.0.0.html (Spec 001,
`specs/001-commits-semver/`). Comments mark rules of the specification as
[SemVer n] and deliberate restrictions of this application as [App] (ADR-0013).

Pure functions only. Every check uses `fullmatch` on ASCII character classes
(`[0-9]`, never `\\d`, which also matches non-ASCII digits), so a trailing newline
or any other extra character is rejected.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from releasenote.commits import BumpLevel

MAX_COMPONENT = 999_999_999  # [App] REQ-13: at most 9 digits per core number
MAX_LENGTH = 256  # [App] REQ-13: longest accepted version text

_NUMBER = re.compile(r"0|[1-9][0-9]*")  # [SemVer 2] no leading zeroes
_IDENTIFIER = re.compile(r"[0-9A-Za-z-]+")  # [SemVer 9, 10]
_NUMERIC = re.compile(r"[0-9]+")


class VersionError(ValueError):
    """A version that is not a supported Semantic Versioning 2.0.0 version."""


@dataclass(frozen=True)
class Version:
    """A semantic version. `str(version)` gives the canonical text."""

    major: int
    minor: int
    patch: int
    prerelease: tuple[str, ...] = ()
    build: tuple[str, ...] = ()

    def __str__(self) -> str:
        text = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            text += "-" + ".".join(self.prerelease)
        if self.build:
            text += "+" + ".".join(self.build)
        return text


def _identifiers(text: str, what: str, numeric_rule: bool) -> tuple[str, ...]:
    parts = text.split(".")
    for part in parts:
        if not _IDENTIFIER.fullmatch(part):
            raise VersionError(f"{what} identifiers must be non-empty [0-9A-Za-z-]")
        if numeric_rule and _NUMERIC.fullmatch(part) and len(part) > 1 and part[0] == "0":
            raise VersionError(f"numeric {what} identifiers must not have leading zeroes")
    return tuple(parts)


def parse_version(text: str) -> Version:
    """Parse a Semantic Versioning 2.0.0 version (REQ-6, REQ-13); raise VersionError."""
    if len(text) > MAX_LENGTH:
        raise VersionError(f"version longer than {MAX_LENGTH} characters")
    rest, plus, build_text = text.partition("+")  # [SemVer 10]
    core, dash, pre_text = rest.partition("-")  # [SemVer 9]
    numbers = core.split(".")
    if len(numbers) != 3:
        raise VersionError("expected MAJOR.MINOR.PATCH")
    for number in numbers:
        if not _NUMBER.fullmatch(number):
            raise VersionError("MAJOR, MINOR and PATCH must be ASCII digits without leading zeroes")
        # MAX_COMPONENT is all nines (tested), so a digit count above its length is
        # exactly a value above it; checked before int() to bound the conversion.
        if len(number) > len(str(MAX_COMPONENT)):
            raise VersionError(f"version component exceeds {MAX_COMPONENT}")
    prerelease = _identifiers(pre_text, "pre-release", numeric_rule=True) if dash else ()
    build = _identifiers(build_text, "build", numeric_rule=False) if plus else ()
    major, minor, patch = (int(n) for n in numbers)
    return Version(major, minor, patch, prerelease, build)


def next_version(current: Version, level: BumpLevel) -> Version | None:
    """Return the next release version, or None for BumpLevel.NONE (REQ-7, REQ-13)."""
    try:
        level = BumpLevel(level)  # also accepts plain ints; anything else is refused
    except ValueError:
        raise VersionError(f"unknown bump level {level!r}") from None
    core = (current.major, current.minor, current.patch)
    if any(type(n) is not int or not 0 <= n <= MAX_COMPONENT for n in core):
        raise VersionError(f"current version components must be integers 0..{MAX_COMPONENT}")
    if level is BumpLevel.NONE:
        return None
    if current.prerelease or current.build:  # [App] SemVer defines no bump from these
        raise VersionError(
            f"cannot bump from a pre-release or build version ({current}); give the release version"
        )
    if level is BumpLevel.MAJOR and current.major == 0:  # [App] 0.y.z policy (ADR-0013)
        level = BumpLevel.MINOR
    if level is BumpLevel.MAJOR:  # [SemVer 8]
        result = Version(current.major + 1, 0, 0)
    elif level is BumpLevel.MINOR:  # [SemVer 7]
        result = Version(current.major, current.minor + 1, 0)
    else:  # BumpLevel.PATCH, the only level left [SemVer 6]
        result = Version(current.major, current.minor, current.patch + 1)
    if max(result.major, result.minor, result.patch) > MAX_COMPONENT:
        raise VersionError(f"the bump would exceed {MAX_COMPONENT} in a version component")
    return result
