"""Tests for releasenote.rendering (Spec 002: REQ-6 to REQ-10, REQ-12; AC-6 to AC-10, AC-12)."""

from __future__ import annotations

import ast
import itertools
import json
import re
import string
import sys
from pathlib import Path

import pytest

from releasenote.commits import Commit, CommitError, analyze, parse_commit
from releasenote.rendering import escape_text, group_commits, render_section
from releasenote.version import Version

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "changelog"

# Written out here on purpose, independently of the module under test (Spec 002 REQ-9, REQ-10).
WHITESPACE = "\t\n\r \u00a0\u1680" + "".join(map(chr, range(0x2000, 0x200B))) + "\u202f\u205f\u3000"
ALWAYS_ESCAPED = "\\`*_[]<>&~|$"
ENTITIES = {"&lt;": "<", "&gt;": ">", "&amp;": "&", "&#42;": "*", "&#95;": "_", "&#126;": "~"}
INVISIBLE_RANGES = [
    (0x00AD, 0x00AD),
    (0x034F, 0x034F),
    (0x061C, 0x061C),
    (0x180E, 0x180E),
    (0x200B, 0x200B),
    (0x200E, 0x200F),
    (0x2060, 0x2064),
    (0x206A, 0x206F),
    (0xFEFF, 0xFEFF),
    (0xFFF9, 0xFFFB),
    (0xE0000, 0xE007F),
    (0xE0100, 0xE01EF),
]
INVISIBLE = [chr(c) for first, last in INVISIBLE_RANGES for c in range(first, last + 1)]


def commits(*messages: str) -> tuple[Commit, ...]:
    result = analyze(messages)
    assert result.invalid == ()
    return result.commits


def section(*messages: str) -> str:
    return render_section(Version(1, 3, 0), "2026-12-22", commits(*messages))


def items(*messages: str) -> list[str]:
    """The lines of the section without headings and blank lines."""
    return [ln for ln in section(*messages).split("\n") if ln and not ln.startswith("#")]


ESCAPE = re.compile(r"\\[!-/:-@\[-`{-~]|&(?:lt|gt|amp|#42|#95|#126);")


def unescape(text: str) -> str:
    """CommonMark 2.4 and 2.5: undo backslash escapes and the six entities, in one pass."""
    return ESCAPE.sub(lambda m: ENTITIES.get(m[0], m[0][1:]), text)


# --- escaping (AC-9) ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("[a](http://x)", r"\[a\](http://x)"),
        ("![a](b)", r"!\[a\](b)"),
        ("<script>", "&lt;script&gt;"),
        ("<!-- x", "&lt;!-- x"),
        ("&lt;", "&amp;lt;"),
        ("`a`", r"\`a\`"),
        ("*a*", "&#42;a&#42;"),
        ("_a_", "&#95;a&#95;"),
        ("~~a~~", "&#126;&#126;a&#126;&#126;"),
        ("a | b", r"a \| b"),
        ("$a$", r"\$a\$"),
        ("a\\", "a\\\\"),
        (r"\*a", r"\\&#42;a"),
        ("# a", r"\# a"),
        ("- a", r"\- a"),
        ("+ a", r"\+ a"),
        ("> a", "&gt; a"),
        ("1. a", r"1\. a"),
        ("1) a", r"1\) a"),
        ("1.", r"1\."),
        ("123456789012) a", r"123456789012\) a"),
        ("---", r"\---"),
        ("===", r"\==="),
        ("[ ] a", r"\[ \] a"),
        ("42", "42"),
        ("2026-12-22 cleanup", "2026-12-22 cleanup"),
        ("1+1=2", "1+1=2"),
        ("...", "..."),
        ("add x.y (beta), fix #12!", "add x.y (beta), fix #12!"),
        ("a - b + c = d # e 1. f 2) g", "a - b + c = d # e 1. f 2) g"),
        ("version 1.2.3", "version 1.2.3"),
        ("\u0661. a", "\u0661. a"),  # an Arabic-Indic digit starts no list
        ("", ""),
    ],
)
def test_escape_text(text: str, expected: str) -> None:
    """AC-9: structure characters are escaped, other punctuation is readable."""
    assert escape_text(text) == expected


def test_escaping_is_complete_and_reversible() -> None:
    """AC-9: all texts of 1 to 3 characters from ASCII punctuation, a letter, digit, space."""
    alphabet = string.punctuation + "a1 "
    assert len(alphabet) == 35
    for length in (1, 2, 3):
        for chars in itertools.product(alphabet, repeat=length):
            text = "".join(chars)
            escaped = escape_text(text)
            assert unescape(escaped) == " ".join(text.split()), text
            rest = ESCAPE.sub("", escaped)
            assert not set(rest) & set(ALWAYS_ESCAPED), text
            assert not re.match(r"[#+=-]|[0-9]+[.)]", escaped), text


def shown(text: str) -> str:
    """What a reader should see: one line, with invisible characters as codes."""
    line = " ".join(re.split(f"[{WHITESPACE}]+", text)).strip(" ")
    return "".join(f"[U+{ord(c):04X}]" if c in INVISIBLE else c for c in line)


@pytest.mark.parametrize("key", ["texts", "automatic", "after_url", "between_urls"])
def test_hostile_texts_are_escaped(key: str) -> None:
    """AC-9, AC-16: the texts of the renderer check. If this test or the fixture changes,
    repeat the check with a real renderer (plan, P-4)."""
    texts = json.loads((FIXTURES / "hostile-texts.json").read_text(encoding="ascii"))[key]
    assert texts
    for text in texts:
        escaped = escape_text(text)
        assert not set(ESCAPE.sub("", escaped)) & set(ALWAYS_ESCAPED), text
        assert unescape(escaped) == shown(text), text


def test_escapes_that_a_url_can_break_are_entities() -> None:
    """AC-9: a renderer can take a backslash after a bare URL as part of the address and
    then cut trailing `*`, `_` and `~` off again. Only these characters keep a backslash."""
    escaped = escape_text("".join(ALWAYS_ESCAPED))
    assert set(re.findall(r"\\(.)", escaped)) == set("\\`[]|$")


def test_escaping_does_not_use_str_translate() -> None:
    """REQ-13: `str.translate` needs quadratic time when most characters get longer."""
    path = Path(__file__).resolve().parents[1] / "src" / "releasenote" / "rendering.py"
    names = {
        n.attr for n in ast.walk(ast.parse(path.read_text("utf-8"))) if isinstance(n, ast.Attribute)
    }
    assert "sub" in names and "translate" not in names


@pytest.mark.parametrize("char", "!\"%'(),./:;?@^{}")
def test_other_punctuation_at_the_start_is_unchanged(char: str) -> None:
    """AC-9: no needless escaping, which undoing the escapes would hide."""
    for text in (f"{char}a", f"{char} a", f"1{char.replace('.', ':').replace(')', ':')} a", "1- a"):
        assert escape_text(text) == text


def test_no_raw_html_character_is_left_after_a_url() -> None:
    """AC-9: a bare URL can swallow a backslash, so `<`, `>` and `&` must be entities."""
    text = escape_text("http://example.invalid/<b title=x>&copy;")
    assert text == "http://example.invalid/&lt;b title=x&gt;&amp;copy;"


# --- whitespace (AC-9) --------------------------------------------------------------------


@pytest.mark.parametrize("char", WHITESPACE, ids=lambda c: f"U+{ord(c):04X}")
def test_each_whitespace_character(char: str) -> None:
    """AC-9: alone, repeated and mixed; removed at both ends."""
    assert escape_text(f"a{char}b") == "a b"
    assert escape_text(f"a{char * 3}b") == "a b"
    assert escape_text(f"a {char}\n{char}b") == "a b"
    assert escape_text(f"{char}a{char}") == "a"
    assert escape_text(char) == ""


def test_whitespace_set_equals_python_whitespace_accepted_by_spec_001() -> None:
    """AC-9: compared over all code points (Unicode 15.0 and 15.1 agree)."""

    def accepted(char: str) -> bool:
        try:
            parse_commit(
                f"feat: a{char}b\n\nbody" if char not in "\r\n" else f"feat: a\n\nb{char}c"
            )
        except CommitError:
            return False
        return True

    python = {c for c in map(chr, range(sys.maxunicode + 1)) if c.isspace()}
    assert {c for c in python if accepted(c)} == set(WHITESPACE)
    assert len(WHITESPACE) == 20


def test_only_the_whitespace_set_is_collapsed() -> None:
    """AC-9: checked over all code points, so nothing else becomes a space."""
    collapsed = {c for c in map(chr, range(sys.maxunicode + 1)) if escape_text(f"a{c}b") == "a b"}
    assert collapsed == set(WHITESPACE)


def test_start_rules_apply_after_whitespace_normalisation() -> None:
    """AC-9: a no-break space cannot hide a block marker."""
    assert escape_text("\u00a0# x") == r"\# x"
    assert escape_text("\u3000\u00a01.\u00a0x") == r"1\. x"


# --- Unicode (AC-10) ----------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "ünïcode ✓",
        "e\u0301 and \u00e9",  # combining and precomposed: no normalisation
        "\U0001f468\u200d\U0001f469\u200d\U0001f467",
        "\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645",
        "\u2800 \u3164",  # known limit of REQ-10
    ],
)
def test_unicode_text_is_unchanged(text: str) -> None:
    assert escape_text(text) == text


def test_every_listed_invisible_character_is_visible() -> None:
    """AC-10: in the scope, the description and a breaking value."""
    for char in INVISIBLE:
        shown = f"\\[U+{ord(char):04X}\\]"
        assert escape_text(f"a{char}b") == f"a{shown}b"
        assert items(f"feat(s{char}c)!: a{char}b\n\nBREAKING CHANGE: c{char}d") == [
            f"- **s{shown}c:** a{shown}b",
            f"  - c{shown}d",
        ]


def test_every_other_character_is_unchanged() -> None:
    """AC-10: over all code points, so the neighbours of each range are covered."""
    special = set(INVISIBLE) | set(WHITESPACE) | set(ALWAYS_ESCAPED)
    assert len(special) == len(INVISIBLE) + len(WHITESPACE) + len(ALWAYS_ESCAPED)  # no overlap
    for char in map(chr, range(sys.maxunicode + 1)):
        if char not in special:
            assert escape_text(f"a{char}b") == f"a{char}b"


# --- groups and items (AC-7, AC-8) --------------------------------------------------------


def test_groups_in_fixed_order() -> None:
    """AC-7."""
    groups = group_commits(commits("fix: a", "feat: b", "chore!: c", "feat!: d", "docs: e"))
    assert [(title, [c.description for c in group]) for title, group in groups] == [
        ("Breaking changes", ["c", "d"]),
        ("Added", ["b"]),
        ("Fixed", ["a"]),
    ]


def test_empty_groups_and_unlisted_types() -> None:
    """AC-7: only used groups; perf and revert are not listed."""
    groups = group_commits(commits("fix: a", "perf: x", "revert: y", "docs: z"))
    assert [title for title, _group in groups] == ["Fixed"]
    assert group_commits(commits("perf: x", "revert: y")) == ()
    assert group_commits(()) == ()


def test_order_and_duplicates_are_kept() -> None:
    """AC-7."""
    assert items("fix: b", "fix: a", "docs: x", "fix: b") == ["- b", "- a", "- b"]


def test_group_commits_accepts_an_iterator() -> None:
    """The commits are read once."""
    assert group_commits(iter(commits("feat: a", "fix: b"))) == group_commits(
        commits("feat: a", "fix: b")
    )


def test_scope_item() -> None:
    """AC-8."""
    assert items("feat(api): add x") == ["- **api:** add x"]


def test_every_breaking_footer_is_a_nested_item() -> None:
    """AC-8: in message order; other footers and the body are left out."""
    message = (
        "fix(api)!: drop y\n\nbody text\n\nBREAKING CHANGE: one\nBREAKING CHANGE #no\n"
        "Refs: #1\nBREAKING-CHANGE: two"
    )
    assert items(message) == ["- **api:** drop y", "  - one", "  - two"]


def test_breaking_without_footer_has_no_nested_item() -> None:
    """AC-8: the description is not repeated."""
    assert items("feat!: x") == ["- x"]


def test_multi_line_breaking_value_stays_one_line() -> None:
    """AC-9."""
    message = "feat: x\n\nBREAKING CHANGE: a\n## x\n\n- b\n1. c"
    assert items(message) == ["- x", "  - a ## x - b 1. c"]


def test_breaking_value_of_no_break_spaces_gives_no_item() -> None:
    """Edge case: the commit is still breaking."""
    text = section("fix: x\n\nBREAKING CHANGE: \u00a0\u202f")
    assert "### Breaking changes\n\n- x\n" in text
    assert "  -" not in text


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("feat(a:b): x", "- **a:b:** x"),
        ("feat(*): x", "- **&#42;:** x"),
        ("feat([x]): x", r"- **\[x\]:** x"),
        ("feat( api\u00a0v2 ): x", "- **api v2:** x"),
        ("feat: !?.,;", "- !?.,;"),
        ("feat: 2026", "- 2026"),
        ("feat: 1.", r"- 1\."),
        ("feat: a\\", "- a\\\\"),
        ("feat: a\ufeffb", r"- a\[U+FEFF\]b"),
        ("feat: 10\u00a0km\u202f!", "- 10 km !"),
    ],
)
def test_item_edge_cases(message: str, expected: str) -> None:
    """Edge cases of the spec for scopes and descriptions."""
    assert items(message) == [expected]


def test_long_description_is_not_wrapped() -> None:
    """Edge case."""
    text = "word " * 5000 + "end"
    assert items(f"feat: {text}") == [f"- {text}"]


# --- section (AC-6, AC-12) ----------------------------------------------------------------


def test_section_layout() -> None:
    """AC-6, AC-12: heading, blank lines, one final line break."""
    assert section("fix: a", "feat: b") == (
        "## [1.3.0] - 2026-12-22\n\n### Added\n\n- b\n\n### Fixed\n\n- a\n"
    )


GOLDEN_MESSAGES = (
    "feat(api): add x.y (beta), fix #12!",
    "docs: not listed",
    "fix: handle <b>HTML</b> & [links](http://example.invalid/a_b)",
    "feat(core)!: drop *old* format\n\nWhy it changed.\n\nBREAKING CHANGE: use the new\nformat\n"
    "Refs: #7\nBREAKING-CHANGE: # not a heading",
    "chore!: remove Python 3.11",
    "feat: ünïcode ✓, 10\u00a0km and a\u200bb",
    "fix: 1. not a list",
)


def test_golden_section() -> None:
    """AC-12: the complete output of one mixed example, byte for byte."""
    expected = (FIXTURES / "expected-section.md").read_bytes()
    actual = section(*GOLDEN_MESSAGES).encode("utf-8")
    assert actual == expected
    assert actual == section(*GOLDEN_MESSAGES).encode("utf-8")


def test_no_line_has_trailing_whitespace_or_other_line_breaks() -> None:
    """AC-12: also for the hostile fixture."""
    texts = json.loads((FIXTURES / "hostile-texts.json").read_text(encoding="ascii"))["texts"]
    text = section(*GOLDEN_MESSAGES, *(f"feat: x\n\nBREAKING CHANGE: {t}" for t in texts))
    assert text.endswith("\n") and not text.endswith("\n\n")
    assert "\r" not in text
    for line in text[:-1].split("\n"):
        assert line == line.rstrip(), line
        assert re.match(r"## \[|### [BAF]|- |  - |$", line), line
