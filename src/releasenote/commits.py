"""Parse Conventional Commits 1.0.0 messages and decide the release level.

Specification: https://www.conventionalcommits.org/en/v1.0.0/ (Spec 001,
`specs/001-commits-semver/`). Comments mark rules of the specification as [CC n]
and deliberate restrictions of this application as [App] (ADR-0013).

Pure functions only: no I/O, no clock, no randomness. Regular expressions are
anchored with `fullmatch` and have no nested quantifiers.
"""

from __future__ import annotations

import enum
import re
from collections.abc import Iterable
from dataclasses import dataclass

BREAKING_TOKENS = frozenset({"BREAKING CHANGE", "BREAKING-CHANGE"})

# [App] REQ-12: NUL and other C0 controls except tab, LF and CR; DEL and C1 controls;
# surrogates; U+2028/U+2029; bidirectional embedding, override and isolate controls.
_REJECTED = re.compile(
    "[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ud800-\udfff\u2028\u2029\u202a-\u202e\u2066-\u2069]"
)
_TYPE = re.compile(r"[A-Za-z][A-Za-z0-9-]*")  # [App] ASCII type (REQ-10)
_SCOPED = re.compile(r"([^()]*)\(([^()]*)\)")  # [CC 4] type(scope)
# [CC 8, 9] token, then ": " or " #", then the value; tokens start with a letter or digit.
_FOOTER = re.compile(r"(BREAKING CHANGE|[A-Za-z0-9][A-Za-z0-9-]*)(: | #)(.*)")
# [App] an upper-case breaking token with a colon but no space after it (REQ-3).
_MALFORMED_BREAKING = re.compile(r"(?:BREAKING CHANGE|BREAKING-CHANGE):(?! ).*")


class CommitError(ValueError):
    """A message that is not a supported Conventional Commits message."""


class BumpLevel(enum.IntEnum):
    """Release level, ordered: NONE < PATCH < MINOR < MAJOR."""

    NONE = 0
    PATCH = 1
    MINOR = 2
    MAJOR = 3


@dataclass(frozen=True)
class Footer:
    """One footer: token, value (may span lines) and separator (': ' or ' #')."""

    token: str
    value: str
    separator: str


@dataclass(frozen=True)
class Commit:
    """A parsed commit message."""

    type: str
    scope: str | None
    description: str
    body: str | None
    footers: tuple[Footer, ...]
    breaking: bool
    breaking_description: str | None


@dataclass(frozen=True)
class Analysis:
    """Result of `analyze`: valid commits, invalid messages and the release level."""

    commits: tuple[Commit, ...]
    invalid: tuple[tuple[int, str], ...]
    level: BumpLevel


def _blank(line: str) -> bool:
    """[App] A blank line contains only spaces and tabs (REQ-11)."""
    return line.strip(" \t") == ""


def _short(text: str) -> str:
    """A short quoted form of user text for error messages."""
    return repr(text if len(text) <= 40 else text[:40] + "...")


def _trim_blank(lines: list[str]) -> list[str]:
    """Remove leading and trailing blank lines."""
    start, end = 0, len(lines)
    while start < end and _blank(lines[start]):
        start += 1
    while end > start and _blank(lines[end - 1]):
        end -= 1
    return lines[start:end]


def _parse_header(line: str) -> tuple[str, str | None, bool, str]:
    """Return (type, scope, bang, description) or raise CommitError naming the rule."""
    colon_at = line.find(":")
    open_at = line.find("(")
    if open_at >= 0 and (colon_at < 0 or open_at < colon_at):
        close_at = line.find(")", open_at)
        if close_at >= 0:  # a scope may contain ':' (REQ-10); look after the scope
            colon_at = line.find(":", close_at)
    if colon_at < 0:
        raise CommitError("header has no ':' after the type (expected 'type(scope)!: text')")
    prefix, rest = line[:colon_at], line[colon_at + 1 :]
    if prefix != prefix.rstrip():
        raise CommitError("whitespace before ':' in the header")
    bang = prefix.endswith("!")  # [CC 13]
    kind = prefix[:-1] if bang else prefix
    scope = None
    if "(" in kind or ")" in kind:
        match = _SCOPED.fullmatch(kind)
        if match is None:
            raise CommitError("malformed scope: write 'type(scope)'")
        kind, scope = match.groups()
        if not scope.strip():  # [App] REQ-10
            raise CommitError("empty scope")
    if not _TYPE.fullmatch(kind):  # [App] REQ-10
        raise CommitError(
            f"invalid type {_short(kind)}: use ASCII letters, digits and hyphens, "
            "starting with a letter"
        )
    # the separator is checked after the type and scope, so reasons name the real fault
    if not rest.startswith(" "):  # [CC 1, 5]
        raise CommitError("':' must be followed by one space and the description")
    description = rest[1:]
    if not description.strip():  # [CC 5]
        raise CommitError("empty description")
    if description[0].isspace():  # [App] REQ-10
        raise CommitError("':' must be followed by exactly one space")
    return kind.lower(), scope, bang, description.rstrip()  # [CC 15] type case


def parse_commit(message: str) -> Commit:
    """Parse one commit message (REQ-1 to REQ-4, REQ-10 to REQ-12).

    Raises CommitError with a reason that names the failed rule.
    """
    text = message.replace("\r\n", "\n").replace("\r", "\n")  # [App] REQ-10
    bad = _REJECTED.search(text)
    if bad is not None:
        line = text.count("\n", 0, bad.start()) + 1
        raise CommitError(f"unsupported character U+{ord(bad.group()):04X} at line {line}")
    lines = _trim_blank(text.split("\n"))  # split on '\n' only, never splitlines()
    if not lines:
        raise CommitError("empty message")
    kind, scope, bang, description = _parse_header(lines[0])
    if len(lines) > 1 and not _blank(lines[1]):  # [App] REQ-11
        raise CommitError("missing blank line after the header")

    body: list[str] = []
    footers: list[tuple[str, str, list[str]]] = []
    previous_blank = False
    for line in lines[1:]:
        if footers or previous_blank:  # [CC 8] footers start after a blank line
            if _MALFORMED_BREAKING.fullmatch(line):
                raise CommitError(
                    "malformed BREAKING CHANGE footer: ':' must be followed by a space"
                )
            match = _FOOTER.fullmatch(line)
            if match is not None:
                footers.append((match[1], match[2], [match[3]]))
                previous_blank = False
                continue
        if footers:
            footers[-1][2].append(line)  # [CC 10] the value continues
        else:
            body.append(line)
        previous_blank = _blank(line)

    parsed = tuple(Footer(t, "\n".join(_trim_blank(v)), s) for t, s, v in footers)
    breaking_footers = [f for f in parsed if f.token in BREAKING_TOKENS and f.separator == ": "]
    if any(not f.value for f in breaking_footers):  # [CC 12]
        raise CommitError("BREAKING CHANGE footer needs a description")
    if breaking_footers:
        breaking_description: str | None = breaking_footers[0].value
    else:
        breaking_description = description if bang else None  # [CC 13]
    body_lines = _trim_blank(body)
    return Commit(
        type=kind,
        scope=scope,
        description=description,
        body="\n".join(body_lines) if body_lines else None,
        footers=parsed,
        breaking=bang or bool(breaking_footers),  # [CC 11]
        breaking_description=breaking_description,
    )


def _level(commit: Commit) -> BumpLevel:
    """[CC FAQ] breaking -> MAJOR, feat -> MINOR, fix -> PATCH; others none (ADR-0013)."""
    if commit.breaking:
        return BumpLevel.MAJOR
    return {"feat": BumpLevel.MINOR, "fix": BumpLevel.PATCH}.get(commit.type, BumpLevel.NONE)


def analyze(messages: Iterable[str]) -> Analysis:
    """Parse every message; list invalid ones and compute the release level (REQ-5)."""
    commits: list[Commit] = []
    invalid: list[tuple[int, str]] = []
    for index, message in enumerate(messages):
        try:
            commits.append(parse_commit(message))
        except CommitError as exc:
            invalid.append((index, str(exc)))
    level = max((_level(c) for c in commits), default=BumpLevel.NONE)
    return Analysis(commits=tuple(commits), invalid=tuple(invalid), level=level)
