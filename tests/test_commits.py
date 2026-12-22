"""Tests for releasenote.commits (specs/001-commits-semver).

Each test names the acceptance criteria it covers. Inputs are synthetic.
"""

from __future__ import annotations

import itertools

import pytest

from releasenote.commits import (
    Analysis,
    BumpLevel,
    Commit,
    CommitError,
    Footer,
    analyze,
    parse_commit,
)

# --- AC-1: header fields (REQ-1) ------------------------------------------------------------


@pytest.mark.parametrize(
    ("message", "type_", "scope", "breaking", "description"),
    [
        ("feat: add x", "feat", None, False, "add x"),
        ("fix(parser): handle y", "fix", "parser", False, "handle y"),
        ("FEAT(API)!: drop z", "feat", "API", True, "drop z"),
        ("docs: update readme", "docs", None, False, "update readme"),
        ("feat: ünïcode ✓", "feat", None, False, "ünïcode ✓"),
        ("Feat: a", "feat", None, False, "a"),
        ("fix(ü): b", "fix", "ü", False, "b"),
        ("build-deps(Core Lib)!: c", "build-deps", "Core Lib", True, "c"),
        ("feat: trailing spaces   ", "feat", None, False, "trailing spaces"),
    ],
)
def test_header_fields(
    message: str, type_: str, scope: str | None, breaking: bool, description: str
) -> None:
    """AC-1."""
    commit = parse_commit(message)
    assert (commit.type, commit.scope, commit.breaking, commit.description) == (
        type_,
        scope,
        breaking,
        description,
    )
    assert commit.body is None
    assert commit.footers == ()


# --- AC-2: violations of the specification (REQ-1, REQ-4) ----------------------------------


@pytest.mark.parametrize(
    ("message", "reason"),
    [
        ("", "empty message"),
        ("   \n\t\n", "empty message"),
        ("feat add x", "no ':'"),
        ("feat:x", "followed by one space"),
        ("feat :x", "whitespace before ':'"),
        ("feat:  x", "exactly one space"),
        ("feat: ", "empty description"),
        ("feat:", "followed by one space"),
        ("feat(a: x", "malformed scope"),
        ("Merge branch 'main'", "no ':'"),
        ('Revert "feat: x"', "invalid type"),
        ("fixup! feat: x", "invalid type"),
    ],
)
def test_spec_violations(message: str, reason: str) -> None:
    """AC-2: each violation raises CommitError naming the failed rule."""
    with pytest.raises(CommitError, match=None) as caught:
        parse_commit(message)
    assert reason in str(caught.value)


# --- AC-3, AC-4: body and footers (REQ-2) ---------------------------------------------------


def test_body_and_footers() -> None:
    """AC-3."""
    message = (
        "fix(io): handle z\n\nFirst paragraph\nstill first.\n\nSecond paragraph.\n\n"
        "Reviewed-by: Z\nRefs #123"
    )
    commit = parse_commit(message)
    assert commit.body == "First paragraph\nstill first.\n\nSecond paragraph."
    assert [(f.token, f.value) for f in commit.footers] == [("Reviewed-by", "Z"), ("Refs", "123")]
    assert [f.separator for f in commit.footers] == [": ", " #"]


def test_footer_directly_after_header() -> None:
    """AC-3 edge case: footer without a body."""
    commit = parse_commit("fix: x\n\nBREAKING CHANGE: y")
    assert commit.body is None
    assert commit.footers == (Footer("BREAKING CHANGE", "y", ": "),)


def test_header_only_with_trailing_blank_lines() -> None:
    """AC-3 edge case."""
    commit = parse_commit("\n\nfeat: x\n\n\n")
    assert (commit.description, commit.body, commit.footers) == ("x", None, ())


def test_multiline_footer_values() -> None:
    """AC-4: a value spans lines until the next footer line."""
    message = "feat: x\n\nBREAKING CHANGE: first line\n  second line\n\nthird line\nRefs: #1"
    commit = parse_commit(message)
    assert commit.footers[0].value == "first line\n  second line\n\nthird line"
    assert commit.footers[1] == Footer("Refs", "#1", ": ")
    assert commit.breaking_description == "first line\n  second line\n\nthird line"


def test_footer_like_body_paragraph_starts_footers() -> None:
    """AC-4: `Note: see below` after a blank line starts the footer section (ADR-0013)."""
    commit = parse_commit("feat: x\n\nNote: see below\nmore text")
    assert commit.body is None
    assert commit.footers == (Footer("Note", "see below\nmore text", ": "),)


@pytest.mark.parametrize("line", ["Reviewed by: Z", "Acked_by: x", "-x: y", "Ünï: z"])
def test_malformed_tokens_are_body_or_continuation(line: str) -> None:
    """AC-4: malformed tokens are body text before the footers, continuation inside."""
    before = parse_commit(f"feat: x\n\n{line}")
    assert before.body == line and before.footers == ()
    inside = parse_commit(f"feat: x\n\nRefs: #1\n{line}")
    assert inside.footers == (Footer("Refs", f"#1\n{line}", ": "),)


# --- AC-5: breaking changes (REQ-3) ---------------------------------------------------------


@pytest.mark.parametrize(
    ("message", "description"),
    [
        ("feat!: x", "x"),
        ("feat(api)!: x", "x"),
        ("fix: x\n\nBREAKING CHANGE: y", "y"),
        ("fix: x\n\nBREAKING-CHANGE: y", "y"),
        ("feat!: x\n\nBREAKING CHANGE: y", "y"),
        ("fix: x\n\nBREAKING CHANGE: first\nBREAKING-CHANGE: second", "first"),
        ("fix: x\n\nBREAKING CHANGE: \n  detail on the next line", "  detail on the next line"),
        ("docs: x\n\nRefs: #1\nBREAKING CHANGE: y", "y"),
    ],
)
def test_breaking(message: str, description: str) -> None:
    """AC-5."""
    commit = parse_commit(message)
    assert commit.breaking is True
    assert commit.breaking_description == description


@pytest.mark.parametrize(
    ("line", "body", "footers"),
    [
        ("Breaking-Change: y", None, (Footer("Breaking-Change", "y", ": "),)),
        ("breaking-change: y", None, (Footer("breaking-change", "y", ": "),)),
        ("BREAKING CHANGE #y", None, (Footer("BREAKING CHANGE", "y", " #"),)),
        ("breaking change: y", "breaking change: y", ()),  # not a token (REQ-2)
    ],
)
def test_other_spellings_are_not_breaking(
    line: str, body: str | None, footers: tuple[Footer, ...]
) -> None:
    """AC-5: only the upper-case tokens with ': ' mark a breaking change."""
    commit = parse_commit(f"fix: x\n\n{line}")
    assert commit.breaking is False
    assert commit.breaking_description is None
    assert (commit.body, commit.footers) == (body, footers)


def test_hash_breaking_footer_does_not_give_the_description() -> None:
    """AC-5: the description comes from the first footer with the ': ' separator."""
    commit = parse_commit("fix: x\n\nBREAKING CHANGE #a\nBREAKING CHANGE: b")
    assert commit.breaking is True
    assert commit.breaking_description == "b"


@pytest.mark.parametrize(
    ("message", "reason"),
    [
        ("fix: x\n\nBREAKING CHANGE: ", "needs a description"),
        ("fix: x\n\nBREAKING CHANGE:    \n\n  \n", "needs a description"),
        ("fix: x\n\nBREAKING-CHANGE: \t", "needs a description"),
        ("fix: x\n\nBREAKING CHANGE:", "malformed BREAKING CHANGE footer"),
        ("fix: x\n\nBREAKING-CHANGE:y", "malformed BREAKING CHANGE footer"),
        ("fix: x\n\nRefs: #1\nBREAKING CHANGE:", "malformed BREAKING CHANGE footer"),
        ("fix: x\n\nbody\n\nBREAKING CHANGE:y", "malformed BREAKING CHANGE footer"),
        ("fix: x\n\nBREAKING CHANGE:\ty", "malformed BREAKING CHANGE footer"),
        ("fix: x\n\nRefs: #1\nBREAKING-CHANGE:\ty", "malformed BREAKING CHANGE footer"),
        # inside the footer section no blank line is needed (REQ-3)
        ("fix: x\n\nRefs: #1\nBREAKING CHANGE:y", "malformed BREAKING CHANGE footer"),
        ("fix: x\n\nNote: a\nmore text\nBREAKING-CHANGE:y", "malformed BREAKING CHANGE footer"),
    ],
)
def test_empty_or_malformed_breaking_footer(message: str, reason: str) -> None:
    """AC-5: an empty or malformed breaking footer is rejected, never silently ignored."""
    with pytest.raises(CommitError) as caught:
        parse_commit(message)
    assert reason in str(caught.value)


def test_breaking_footer_inside_a_body_paragraph_is_body_text() -> None:
    """AC-5/AC-14: a footer needs a blank line before it (REQ-2)."""
    commit = parse_commit("fix: x\n\nbody line\nBREAKING CHANGE: y")
    assert commit.breaking is False
    assert commit.body == "body line\nBREAKING CHANGE: y"


def test_malformed_breaking_line_directly_after_body_text_is_body_text() -> None:
    """AC-5: before the footer section, REQ-3 rejects it only after a blank line."""
    commit = parse_commit("fix: x\n\nbody line\nBREAKING CHANGE:y")
    assert commit.breaking is False
    assert commit.body == "body line\nBREAKING CHANGE:y"


# --- AC-6: analysis (REQ-5) -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("messages", "level"),
    [
        ([], BumpLevel.NONE),
        (["docs: a", "revert: b"], BumpLevel.NONE),
        (["fix: a"], BumpLevel.PATCH),
        (["fix: a", "feat: b"], BumpLevel.MINOR),
        (["feat: a", "chore!: b"], BumpLevel.MAJOR),
        (["perf: a"], BumpLevel.NONE),
        (["Merge x", "bad", 'Revert "y"'], BumpLevel.NONE),
        (["docs: a\n\nBREAKING CHANGE: b"], BumpLevel.MAJOR),
    ],
)
def test_analyze_levels(messages: list[str], level: BumpLevel) -> None:
    """AC-6."""
    assert analyze(messages).level is level


def test_analyze_lists_invalid_messages() -> None:
    """AC-6: invalid messages are listed with index and reason and ignored."""
    result = analyze(["Merge x", "fix: a"])
    assert isinstance(result, Analysis)
    assert result.level is BumpLevel.PATCH
    assert len(result.invalid) == 1
    index, reason = result.invalid[0]
    assert index == 0 and "no ':'" in reason
    assert [c.description for c in result.commits] == ["a"]


def test_analyze_order_does_not_change_the_level() -> None:
    """AC-6: every permutation gives the same level."""
    messages = ["fix: a", "feat: b", "chore!: c", "Merge x"]
    levels = {analyze(p).level for p in itertools.permutations(messages)}
    assert levels == {BumpLevel.MAJOR}


def test_analyze_accepts_any_iterable() -> None:
    """AC-6: a generator is consumed once, in order."""
    result = analyze(m for m in ["bad", "feat: a", "worse"])
    assert [i for i, _ in result.invalid] == [0, 2]
    assert result.level is BumpLevel.MINOR


def test_bump_levels_are_ordered() -> None:
    """AC-6: NONE < PATCH < MINOR < MAJOR."""
    assert BumpLevel.NONE < BumpLevel.PATCH < BumpLevel.MINOR < BumpLevel.MAJOR


# --- AC-13: header restrictions (REQ-10) ----------------------------------------------------


@pytest.mark.parametrize(
    ("message", "reason"),
    [
        ("feat:  x", "exactly one space"),
        ("feat:\tx", "followed by one space"),
        ("feat(): x", "empty scope"),
        ("feat( ): x", "empty scope"),
        ("feat(a(b)): x", "malformed scope"),
        ("feat(a)(b): x", "malformed scope"),
        ("feat(a) : x", "whitespace before ':'"),
        ("1feat: x", "invalid type"),
        ("fe at: x", "invalid type"),
        ("feat_x: x", "invalid type"),
        ("fëat: x", "invalid type"),
        ("feat!!: x", "invalid type"),
        (": x", "invalid type"),
        ("(a): x", "invalid type"),
    ],
)
def test_header_restrictions(message: str, reason: str) -> None:
    """AC-13."""
    with pytest.raises(CommitError) as caught:
        parse_commit(message)
    assert reason in str(caught.value)


def test_line_endings_are_normalised() -> None:
    """AC-13: mixed \\r\\n, \\r and \\n give the same result as \\n."""
    lf = "feat(x): y\n\nbody one\nbody two\n\nRefs: #1\nmore"
    mixed = "feat(x): y\r\n\rbody one\r\nbody two\n\r\nRefs: #1\rmore\r\n"
    assert parse_commit(mixed) == parse_commit(lf)


def test_surrounding_blank_lines_are_ignored() -> None:
    """AC-13."""
    assert parse_commit(" \n\t\nfeat: x\n \n") == parse_commit("feat: x")


def test_long_invalid_type_is_shortened_in_the_reason() -> None:
    """AC-13: reasons stay short even for long input."""
    with pytest.raises(CommitError) as caught:
        parse_commit("x" * 5000 + "_: y")
    assert len(str(caught.value)) < 200


# --- AC-14: body separator (REQ-11) ---------------------------------------------------------


def test_missing_blank_line_after_header_is_rejected() -> None:
    """AC-14."""
    with pytest.raises(CommitError, match="missing blank line after the header"):
        parse_commit("feat: x\nbody")


@pytest.mark.parametrize("separator", ["\n \t \n", "\n\n\n\n"])
def test_blank_separators_are_accepted(separator: str) -> None:
    """AC-14: whitespace-only lines are blank; several blank lines are accepted."""
    commit = parse_commit(f"feat: x{separator}body")
    assert commit.body == "body"


def test_footer_like_line_without_blank_line_stays_in_body() -> None:
    """AC-14."""
    commit = parse_commit("feat: x\n\nbody text\nRefs: #1")
    assert commit.body == "body text\nRefs: #1"
    assert commit.footers == ()


# --- AC-15: character policy (REQ-12) -------------------------------------------------------

REJECTED = [0x00, 0x01, 0x1B, 0x7F, 0x85, 0xD800, 0xDFFF, 0x2028, 0x2029, 0x202E, 0x2066]
BOUNDARIES = [0x08, 0x0B, 0x0C, 0x0E, 0x1F, 0x80, 0x9F, 0x202A, 0x2069]


@pytest.mark.parametrize("code", REJECTED + BOUNDARIES, ids=lambda c: f"U+{c:04X}")
@pytest.mark.parametrize("where", ["header", "body", "footer"])
def test_rejected_characters(code: int, where: str) -> None:
    """AC-15: each rejected code point is named, wherever it appears."""
    char = chr(code)
    message = {
        "header": f"feat: a{char}b",
        "body": f"feat: a\n\nbody {char} text",
        "footer": f"feat: a\n\nRefs: x{char}",
    }[where]
    with pytest.raises(CommitError) as caught:
        parse_commit(message)
    assert f"U+{code:04X}" in str(caught.value)
    assert ("line 1" if where == "header" else "line 3") in str(caught.value)


@pytest.mark.parametrize(
    "code", [0x09, 0x0A, 0x0D, 0x20, 0x7E, 0xA0, 0x2027, 0x202F, 0x2065, 0x206A]
)
def test_neighbouring_characters_are_accepted(code: int) -> None:
    """AC-15: the code points next to the rejected ranges are allowed."""
    commit = parse_commit(f"feat: a\n\nbody {chr(code)} text")
    expected = "body \n text" if code == 0x0D else f"body {chr(code)} text"
    assert commit.body == expected


def test_tab_and_emoji_are_accepted() -> None:
    """AC-15."""
    commit = parse_commit("feat: ship it 🚀\n\n\tindented body")
    assert commit.description == "ship it 🚀"
    assert commit.body == "\tindented body"


# --- AC-10: robustness (REQ-4, REQ-8) -------------------------------------------------------


def generated_messages() -> list[str]:
    big = "x" * 100_000
    return [
        f"feat: {big}",
        f"feat: x\n\n{big}",
        ":" * 50_000,
        "feat" + ":" * 50_000,
        "(" * 10_000 + "feat: x",
        "feat" + ")" * 10_000 + ": x",
        "feat" + "!" * 10_000 + ": x",
        "feat(" + "a" * 100_000 + "): x",
        "feat: x\n\n" + "\n".join(f"Token-{i}: value {i}" for i in range(5_000)),
        "feat: x\n\n" + "BREAKING CHANGE: y\n" * 5_000,
        "\n" * 100_000,
        "feat: x\n" + "\n" * 100_000 + "body",
        *(f"feat: x{chr(c)}" for c in REJECTED),
        "\ud800\udc00",
    ]


def test_robustness() -> None:
    """AC-10: generated inputs give a Commit or CommitError, nothing else."""
    for message in generated_messages():
        try:
            result = parse_commit(message)
        except CommitError:
            continue
        assert isinstance(result, Commit)


def test_robustness_through_analyze() -> None:
    """AC-10: analyze never raises for generated inputs."""
    result = analyze(generated_messages())
    assert len(result.commits) + len(result.invalid) == len(generated_messages())


def test_many_footers_are_parsed() -> None:
    """AC-10: 5 000 footers are all kept."""
    message = "feat: x\n\n" + "\n".join(f"Token-{i}: value {i}" for i in range(5_000))
    assert len(parse_commit(message).footers) == 5_000


# --- review follow-ups (M7 Spec 001 reviews, round 1) ---------------------------------------


@pytest.mark.parametrize(
    ("message", "type_", "scope", "breaking", "description"),
    [
        ("feat(api:v2)!: x", "feat", "api:v2", True, "x"),
        ("fix(ui:button): x", "fix", "ui:button", False, "x"),
        ("feat(a:b:c): x: y", "feat", "a:b:c", False, "x: y"),
    ],
)
def test_scope_may_contain_colon(
    message: str, type_: str, scope: str, breaking: bool, description: str
) -> None:
    """AC-1/AC-13: REQ-10 forbids only parentheses and line breaks in a scope."""
    commit = parse_commit(message)
    assert (commit.type, commit.scope, commit.breaking, commit.description) == (
        type_,
        scope,
        breaking,
        description,
    )


@pytest.mark.parametrize(
    ("message", "scope", "description", "level"),
    [
        ("fix: handle f(x)", None, "handle f(x)", BumpLevel.PATCH),
        ("feat: add parser (beta)", None, "add parser (beta)", BumpLevel.MINOR),
        ("feat: call f(x): y", None, "call f(x): y", BumpLevel.MINOR),
        ("feat(api): use g(a:b)", "api", "use g(a:b)", BumpLevel.MINOR),
    ],
)
def test_parentheses_in_description_are_not_a_scope(
    message: str, scope: str | None, description: str, level: BumpLevel
) -> None:
    """AC-1: a '(' after the separator does not start a scope."""
    commit = parse_commit(message)
    assert (commit.scope, commit.description) == (scope, description)
    result = analyze([message])
    assert result.invalid == () and result.level is level


def test_colon_scope_counts_for_the_level() -> None:
    """AC-6: a breaking change with a colon in the scope is not lost."""
    result = analyze(["feat(ui:button)!: x"])
    assert result.level is BumpLevel.MAJOR and result.invalid == ()


@pytest.mark.parametrize(
    ("message", "reason"),
    [
        ("feat(a:b x", "malformed scope"),
        ("feat(a:b)", "no ':'"),
        ("feat(a:b) : x", "whitespace before ':'"),
        ("Merge pull request #1 from a/b(c)", "no ':'"),
    ],
)
def test_colon_scope_errors(message: str, reason: str) -> None:
    """AC-13: reasons stay precise around scopes with colons."""
    with pytest.raises(CommitError) as caught:
        parse_commit(message)
    assert reason in str(caught.value)


def req12_rejected() -> set[int]:
    """The REQ-12 set, built from the spec's ranges, not from the implementation."""
    ranges = [
        (0x00, 0x08), (0x0B, 0x0C), (0x0E, 0x1F), (0x7F, 0x7F), (0x80, 0x9F),
        (0xD800, 0xDFFF), (0x2028, 0x2029), (0x202A, 0x202E), (0x2066, 0x2069),
    ]  # fmt: skip
    return {c for low, high in ranges for c in range(low, high + 1)}


def test_every_rejected_code_point_is_named() -> None:
    """AC-10/AC-15: each of the REQ-12 code points is rejected and named."""
    rejected = req12_rejected()
    assert len(rejected) == 2_121  # 9 + 2 + 18 + 1 + 32 + 2048 + 2 + 5 + 4
    for code in sorted(rejected):
        with pytest.raises(CommitError) as caught:
            parse_commit(f"feat: a{chr(code)}")
        assert f"unsupported character U+{code:04X} at line 1" in str(caught.value)


def test_every_other_code_point_is_accepted_by_the_character_check() -> None:
    """AC-15: no code point outside REQ-12 (up to U+2FFFF) is rejected as a character."""
    rejected = req12_rejected() | {0x0A, 0x0D}
    for code in range(0x30000):
        if code in rejected:
            continue
        try:
            parse_commit(f"feat: a{chr(code)}")
        except CommitError as exc:
            assert "unsupported character" not in str(exc), f"U+{code:04X}"


@pytest.mark.parametrize(
    "message",
    ["feat: a\r\rbody \x00", "feat: a\r\n\r\nbody \x00", "feat: a\r\n\r\nbody \x00\r\n\r\nmore"],
)
def test_rejected_character_line_number_with_cr(message: str) -> None:
    """AC-15: line numbers count logical lines whatever the line endings."""
    with pytest.raises(CommitError, match="U\\+0000 at line 3"):
        parse_commit(message)


def test_footer_token_may_start_with_digit() -> None:
    """AC-4: REQ-2 tokens start with a letter or a digit."""
    commit = parse_commit("feat: x\n\n2nd-reviewer: Z")
    assert commit.body is None
    assert commit.footers == (Footer("2nd-reviewer", "Z", ": "),)
    commit = parse_commit("feat: x\n\nRefs: #1\n42 #7")
    assert commit.footers == (Footer("Refs", "#1", ": "), Footer("42", "7", " #"))


def test_lowercase_malformed_breaking_is_body() -> None:
    """AC-5: only the upper-case malformed spellings are rejected."""
    commit = parse_commit("fix: x\n\nbreaking change:y")
    assert commit.body == "breaking change:y"
    assert commit.breaking is False


def test_second_empty_breaking_footer_is_rejected() -> None:
    """AC-5: every breaking footer needs a description, not only the first."""
    with pytest.raises(CommitError, match="needs a description"):
        parse_commit("fix: x\n\nBREAKING CHANGE: a\nBREAKING-CHANGE: ")


def test_robustness_outcomes() -> None:
    """AC-10: large inputs keep their content and give the expected reasons."""
    big = "x" * 100_000
    assert len(parse_commit(f"feat: {big}").description) == 100_000
    assert parse_commit(f"feat: x\n\n{big}").body == big
    many = parse_commit("feat: x\n\n" + "BREAKING CHANGE: y\n" * 5_000)
    assert many.breaking and many.breaking_description == "y" and len(many.footers) == 5_000
    with pytest.raises(CommitError, match="invalid type"):
        parse_commit(":" * 50_000)
    with pytest.raises(CommitError, match="malformed scope"):
        parse_commit("(" * 10_000 + "feat: x")
