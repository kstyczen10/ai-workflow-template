"""Escape commit text and render one Markdown changelog section.

Spec 002 (`specs/002-changelog-cli/`), REQ-6 to REQ-10 and REQ-12. Comments mark
rules of CommonMark 0.31.2 (https://spec.commonmark.org/0.31.2/) as [CM n], of Keep a
Changelog 1.1.0 (https://keepachangelog.com/en/1.1.0/) as [KaC], and policies of this
application as [App] (ADR-0014).

Pure functions only: no I/O, no clock. Commit text is untrusted.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from releasenote.commits import BREAKING_TOKENS, Commit
from releasenote.version import Version

# [App] REQ-9: Unicode White_Space without the characters that Spec 001 rejects.
# A fixed list, not "\s", which depends on the Unicode version of Python.
_WHITESPACE = re.compile("[\t\n\r \u00a0\u1680\u2000-\u200a\u202f\u205f\u3000]+")

# These characters can start or end inline structure anywhere in a text.
_BACKSLASHED = "\\`[]|$"  # [CM 2.4]
# [CM 2.5] Entities, not backslashes. GitHub takes a backslash after a bare URL as part of
# the address: a raw "<" or "&" would follow it, and trailing "*", "_" and "~" are cut off
# from the address again and become active (both confirmed with synthetic texts).
_ENTITIES = {
    "<": "&lt;", ">": "&gt;", "&": "&amp;", "*": "&#42;", "_": "&#95;", "~": "&#126;",
}  # fmt: skip

# [App] REQ-10: invisible characters that can mislead a reader (first, last).
_INVISIBLE = (
    (0x00AD, 0x00AD),  # soft hyphen
    (0x034F, 0x034F),  # combining grapheme joiner
    (0x061C, 0x061C),  # Arabic letter mark
    (0x180E, 0x180E),  # Mongolian vowel separator
    (0x200B, 0x200B),  # zero width space
    (0x200E, 0x200F),  # left-to-right and right-to-left marks
    (0x2060, 0x2064),  # word joiner and invisible operators
    (0x206A, 0x206F),  # deprecated format characters
    (0xFEFF, 0xFEFF),  # byte order mark
    (0xFFF9, 0xFFFB),  # interlinear annotation
    (0xE0000, 0xE007F),  # tag characters
    (0xE0100, 0xE01EF),  # supplementary variation selectors
)

_REPLACEMENTS = (
    {char: "\\" + char for char in _BACKSLASHED}
    | _ENTITIES
    | {chr(code): f"\\[U+{code:04X}\\]" for a, b in _INVISIBLE for code in range(a, b + 1)}
)
# Not str.translate: its time grows quadratically when most characters get longer (measured).
_SPECIAL = re.compile(
    "["
    + re.escape(_BACKSLASHED + "".join(_ENTITIES))
    + "".join(f"{chr(a)}-{chr(b)}" for a, b in _INVISIBLE)
    + "]"
)

# [CM 4.1, 4.2, 4.3, 5.2] Block structure that a text could start: thematic breaks,
# headings, setext underlines and list items.
_BLOCK_START = re.compile(r"[#+=-]|[0-9]+[.)]")


def escape_text(text: str) -> str:
    """Return the text as one line of Markdown that renders as plain text (REQ-9, REQ-10)."""
    text = _WHITESPACE.sub(" ", text).strip(" ")
    text = _SPECIAL.sub(lambda match: _REPLACEMENTS[match[0]], text)
    start = _BLOCK_START.match(text)
    if start is None:
        return text
    marker = start.end() - 1  # the last character of the match is the one to escape
    return f"{text[:marker]}\\{text[marker:]}"


def group_commits(commits: Iterable[Commit]) -> tuple[tuple[str, tuple[Commit, ...]], ...]:
    """Return the non-empty groups (title, commits) in their fixed order (REQ-7).

    Commits of other types are in no group, unless they are breaking.
    """
    breaking: list[Commit] = []
    added: list[Commit] = []
    fixed: list[Commit] = []
    for commit in commits:
        if commit.breaking:
            breaking.append(commit)
        elif commit.type == "feat":
            added.append(commit)
        elif commit.type == "fix":
            fixed.append(commit)
    groups = (("Breaking changes", breaking), ("Added", added), ("Fixed", fixed))  # [KaC, App]
    return tuple((title, tuple(group)) for title, group in groups if group)


def _item(commit: Commit) -> list[str]:
    """The lines of one commit: the item and one nested item per breaking footer (REQ-8)."""
    scope = "" if commit.scope is None else f"**{escape_text(commit.scope)}:** "
    lines = [f"- {scope}{escape_text(commit.description)}"]
    for footer in commit.footers:
        if footer.token in BREAKING_TOKENS and footer.separator == ": ":  # Spec 001 REQ-3
            value = escape_text(footer.value)
            if value:
                lines.append(f"  - {value}")
    return lines


def render_section(version: Version, release_date: str, commits: Iterable[Commit]) -> str:
    """Render the changelog section of one release (REQ-6 to REQ-8, REQ-12).

    `release_date` is trusted: the caller has checked that it is YYYY-MM-DD.
    """
    blocks = [f"## [{version}] - {release_date}"]  # [KaC]
    for title, group in group_commits(commits):
        blocks.append(f"### {title}")
        blocks.append("\n".join(line for commit in group for line in _item(commit)))
    return "\n\n".join(blocks) + "\n"
