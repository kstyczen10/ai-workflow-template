# Spec 001: Conventional Commits parsing and Semantic Versioning

- Status: Implemented
- Feature: 001-commits-semver
- Owner: Krystian Styczeń
- Related: M7 (roadmap), ADR-0003, ADR-0013 (accepted), Conventional Commits 1.0.0 (https://www.conventionalcommits.org/en/v1.0.0/), Semantic Versioning 2.0.0 (https://semver.org/spec/v2.0.0.html)

## Problem

`releasenote` is the demo application that proves the template's workflow
(ADR-0003). Its core is missing: nothing turns commit messages into a release
decision. Without a correct, well-tested parser and version calculator, the
changelog and CLI of Spec 002 have nothing to build on, and the reviewer subagents
have no real application code to review.

## Goals

- Parse a single commit message according to Conventional Commits 1.0.0 into an
  immutable, typed result, or reject it with a specific reason.
- Decide the release level (none, patch, minor, major) for a list of messages.
- Parse, format and bump versions according to Semantic Versioning 2.0.0.
- Pure, deterministic standard-library functions that Spec 002 can call.
- Keep the rules the official specifications impose separate from the deliberate
  restrictions and policies of this application.

## Non-goals

- Reading files or stdin, splitting the input into messages, rendering Markdown and
  the command-line interface (Spec 002).
- Calling `git` or any subprocess, network access, reading the clock or randomness.
- Producing pre-release or build-metadata versions, or bumping from them.
- Version precedence and sorting beyond what the bump needs.
- `revert` semantics (the Conventional Commits specification leaves them undefined).
- Moving from `0.y.z` to `1.0.0` automatically.

## Requirements

Each requirement names its source. **[CC n]** is a rule of Conventional Commits 1.0.0
and **[SemVer n]** a rule of Semantic Versioning 2.0.0. **[App]** marks a deliberate
restriction or policy of this application, recorded in ADR-0013; it is not imposed by
either specification.

Requirements from the official specifications:

- REQ-1: [CC 1, 4, 5, 15] `parse_commit(message)` parses the header
  `type[(scope)][!]: description`. The type is matched case-insensitively and
  returned in lower case. The scope is optional and written in parentheses. The `!`
  is optional and comes directly before the colon. The separator is a colon followed
  by a space, and the description follows it directly.
- REQ-2: [CC 6, 8, 9, 10] The body is optional and starts after a blank line
  following the header. The footers are optional and start after a blank line.
  - A footer line is a token, then `: ` or ` #`, then a value.
  - A token is a word of letters, digits and hyphens that starts with a letter or
    digit, or the exact text `BREAKING CHANGE`.
  - A footer value may span several lines and ends where the next footer line
    starts.
- REQ-3: [CC 11, 12, 13, 15, 16] A commit is breaking if the header has `!`, or if a
  footer has the token `BREAKING CHANGE` or `BREAKING-CHANGE`, in upper case, with
  the `: ` separator.
  - `breaking_description` is the value of the first such footer, or the
    description if only `!` marks the change.
  - Other spellings do not mark a breaking change. Those that are footer lines under
    REQ-2 (`Breaking-Change: y`, `BREAKING CHANGE #y`) are ordinary footers.
    `breaking change: y` is not a footer line, so it is body or continuation text.
  - [CC 12; App for the error] A breaking-change footer with an empty description
    (only spaces after `: `, on every line of the value) raises `CommitError`.
  - [App] An upper-case `BREAKING CHANGE` or `BREAKING-CHANGE` line that has a colon
    without the following space (`BREAKING CHANGE:` at the end of a line, or
    `BREAKING CHANGE:x`) raises `CommitError` if it directly follows a blank line or
    is anywhere inside the footer section. Without this rule such a line would
    silently become body or continuation text, and the breaking change would be
    missed. Directly after body text, before the footer section, it is body text
    (REQ-11).
  - [App] Other malformed footer tokens (`Reviewed by: Z`, `Acked_by: x`,
    `-x: y`) are not footer lines. They are body text before the footer section, and
    continuation text inside it.
- REQ-6: [SemVer 2, 9, 10] `parse_version(text)` accepts exactly the Semantic
  Versioning 2.0.0 grammar:
  - `MAJOR.MINOR.PATCH`, with non-negative integers and no leading zeroes;
  - an optional pre-release: `-` and dot-separated, non-empty identifiers of
    `[0-9A-Za-z-]`, where numeric identifiers have no leading zeroes;
  - optional build metadata: `+` and dot-separated, non-empty identifiers of
    `[0-9A-Za-z-]`.

  Any other input, including a `v` prefix, surrounding whitespace and an empty
  string, raises `VersionError` (a subclass of `ValueError`). [App] Validation
  matches the full string (`re.fullmatch`), so a trailing `\n` or `\r\n` is rejected. `str(version)` returns
  the canonical text, so `str(parse_version(s)) == s` for every valid `s`.
- REQ-7: [SemVer 6, 7, 8; App for `0.y.z` and pre-release bases]
  `next_version(current, level)` returns the next release version:
  - `MAJOR` gives `X+1.0.0`, `MINOR` gives `X.Y+1.0` and `PATCH` gives `X.Y.Z+1`.
  - `NONE` returns `None` for any valid version, even when `current` has a
    pre-release or build metadata.
  - [App] When the major version is `0`, `MAJOR` is treated as `MINOR`.
  - [App] For `PATCH`, `MINOR` or `MAJOR`, a current version with a pre-release or
    build metadata raises `VersionError`.

Requirements of this application:

- REQ-4: [App] A message that violates REQ-1, REQ-10, REQ-11 or REQ-12 raises
  `CommitError`, a subclass of `ValueError`, with a reason that names the failed
  rule. Every input string either yields a `Commit` or raises `CommitError`. No
  other exception type escapes, and no partially parsed result is returned.
- REQ-5: [App, after the CC FAQ] `analyze(messages)` parses every message in order.
  - A message that fails is listed in `invalid` with its zero-based index and
    reason, and is ignored for the release level.
  - The level is `MAJOR` if any valid commit is breaking, otherwise `MINOR` if any
    has type `feat`, otherwise `PATCH` if any has type `fix`, otherwise `NONE`.
  - Other types have no effect unless they are breaking.
- REQ-8: [App] The modules use the standard library only.
  - They perform no I/O and import no subprocess, network, clock or randomness
    modules.
  - They return immutable results and give the same output for the same input.
  - Parsing uses regular expressions without nested quantifiers, so time grows
    linearly with input size.
- REQ-9: [App] Line coverage and branch coverage of `src/releasenote` are each at
  least 90%, and CI enforces each figure separately. Every edge case listed in this
  spec has a test.
- REQ-10: [App, deliberate header restrictions] These header rules are stricter
  than the specification:
  - The type starts with an ASCII letter and contains only ASCII letters, digits
    and hyphens.
  - The scope is non-empty and contains no parentheses or line breaks.
  - The separator is exactly one colon and one space, and the description is
    non-blank.
  - Leading and trailing blank lines of the whole message are ignored.
  - `\r\n` and `\r` are treated as `\n`. Lines are split only on `\n`.
- REQ-11: [App, body separator] The header must be followed by the end of the
  message or by a blank line. A line that contains only spaces or tabs counts as
  blank.
  - A non-blank line directly after the header is a malformed body separator and
    raises `CommitError`.
  - Several blank lines between the parts are accepted and are not part of the body.
  - A line that looks like a footer but does not follow a blank line is body text,
    because REQ-2 requires a blank line before the footers.
- REQ-12: [App, character policy] The message may contain any Unicode text except
  the following code points, each of which raises `CommitError` naming it
  (`U+XXXX`):
  - NUL (U+0000);
  - the other C0 control characters except tab, line feed and carriage return
    (U+0001–U+0008, U+000B, U+000C, U+000E–U+001F);
  - DEL (U+007F);
  - the C1 control characters (U+0080–U+009F);
  - surrogate code points (U+D800–U+DFFF), which are invalid Unicode in a Python
    `str`;
  - the line and paragraph separators U+2028 and U+2029;
  - the bidirectional embedding, override and isolate controls U+202A–U+202E and
    U+2066–U+2069.

  Decoding bytes and byte-level invalid UTF-8 are handled by Spec 002 at the input
  edge.
- REQ-13: [App, numeric limits] `MAX_COMPONENT` is `999999999`, so a component has
  at most 9 digits. It applies the same way to parsing and to increments:
  - `parse_version` raises `VersionError` for a major, minor or patch number above
    `MAX_COMPONENT`.
  - `next_version` raises `VersionError` when an increment would exceed it.
  - `next_version` also raises `VersionError`, for every level including `NONE`, if a
    `Version` built without `parse_version` has a component that is not an integer
    from 0 to `MAX_COMPONENT`.
  - `parse_version` also raises `VersionError` for input longer than 256 characters.
- REQ-14: [App, documentation] ADR-0013 records the application-specific decisions,
  separately from the rules of the official specifications:
  - the `0.y.z` bump policy;
  - the refusal to bump from a pre-release or build version;
  - no `v` prefix in the core;
  - which types bump;
  - the handling of invalid messages;
  - the strict `BREAKING CHANGE` spelling;
  - the footer section start;
  - the header, separator and character restrictions;
  - the numeric limits.
- REQ-15: [App, review] All three reviewer subagents (`code-reviewer`,
  `security-reviewer`, `qa-engineer`) review this feature on an M6 review packet.
  Each review report must be:
  - complete (`Coverage: complete`);
  - valid against `agent_report.validate(report, packet)`;
  - sanitised (`unsanitized(report) == []`);
  - stored in `docs/reports/M7-reviews/`.

  Every critical or high finding is fixed, or the human's decision on it is recorded.
- REQ-16: [App, reporting] A Spec 001 progress report,
  `docs/reports/M7-spec001-progress.md`, records the results of this feature. It is
  separate from the final M7 milestone report.

## Acceptance criteria

- AC-1 (REQ-1): The following headers parse to the stated fields:
  - `feat: add x`: type `feat`, no scope, description `add x`.
  - `fix(parser): handle y`: scope `parser`.
  - `FEAT(API)!: drop z`: type `feat`, scope `API`, breaking.
  - `docs: update readme`: type `docs`.
  - `feat: ünïcode ✓`: description kept unchanged.
- AC-2 (REQ-1, REQ-4): Each of these raises `CommitError` with a reason:
  - an empty or blank message, or a message without a header colon;
  - `feat:x`, `feat :x`, `feat: ` and `feat:` (separator or description);
  - `feat(a: x` (unclosed scope);
  - `Merge branch 'main'` and `Revert "feat: x"`.
- AC-3 (REQ-2): Given a header, a blank line, a two-paragraph body, a blank line
  and the footers `Reviewed-by: Z` and `Refs #123`, the body is both paragraphs and
  the footers are `(Reviewed-by, Z)` and `(Refs, 123)`.
- AC-4 (REQ-2): A footer value that spans several lines keeps them, until the next
  footer line starts a new footer. A body paragraph that starts with a footer line
  after a blank line (`Note: see below`) starts the footer section. Malformed
  tokens (`Reviewed by: Z`, `Acked_by: x`, `-x: y`) are body text before the footer
  section and continuation text inside it.
- AC-5 (REQ-3): The following messages produce these breaking results:
  - `feat!: x` is breaking with breaking description `x`.
  - `fix: x` followed by a blank line and `BREAKING CHANGE: y` is breaking with `y`.
  - The same message with `BREAKING-CHANGE: y` is also breaking.
  - `feat!: x` with a `BREAKING CHANGE: y` footer is breaking once, with `y`.
  - Two breaking footers give the first value.
  - The footers `breaking change: y`, `Breaking-Change: y` and `BREAKING CHANGE #y`
    do not make a commit breaking.
  - `BREAKING CHANGE: ` with an empty value (also when only blank continuation
    lines follow), `BREAKING CHANGE:` at the end of the line, and `BREAKING-CHANGE:y`
    each raise `CommitError`. `BREAKING CHANGE: ` followed by a non-blank
    continuation line is breaking, with that text.
  - `BREAKING CHANGE:y` directly after another footer line, with no blank line
    between them, raises `CommitError`. Directly after body text it stays in the body.
- AC-6 (REQ-5): `analyze` gives these levels:
  - `[]` gives `NONE`.
  - `["docs: a", "revert: b"]` gives `NONE`.
  - `["fix: a"]` gives `PATCH`.
  - `["fix: a", "feat: b"]` gives `MINOR`.
  - `["feat: a", "chore!: b"]` gives `MAJOR`.
  - `["Merge x", "fix: a"]` gives `PATCH`, with one entry in `invalid` at index 0
    and a reason.
  - A list of only invalid messages gives `NONE`.
  - The order of the messages does not change the level.
- AC-7 (REQ-6): `parse_version` accepts these strings and round-trips them:
  - `0.0.0`, `1.2.3` and `10.20.30`;
  - `1.0.0-alpha`, `1.0.0-alpha.1`, `1.0.0-0.3.7`, `1.0.0-x.7.z.92` and `1.0.0--`;
  - `1.0.0-alpha+001`, `1.0.0+20130313144700` and `1.0.0-beta+exp.sha.5114f85`.
- AC-8 (REQ-6): `parse_version` raises `VersionError` for each of these:
  - `""`, `1`, `1.2`, `1.2.3.4`, `01.2.3`, `1.02.3` and `1.2.03`;
  - `-1.2.3`, `v1.2.3`, ` 1.2.3`, `1.2.3 `, `1.2.3-`, `1.2.3-01`, `1.2.3-a..b`,
    `1.2.3-a_b`, `1.2.3+` and `1.2.3+a..b`;
  - `1.2.3\n`, `1.2.3\r\n`, `\n1.2.3` and `1.2.3\x00`;
  - `1.2.3` written with full-width digits.
- AC-9 (REQ-7): `next_version` gives these results:
  - from `1.2.3`: `2.0.0` for `MAJOR`, `1.3.0` for `MINOR`, `1.2.4` for `PATCH`,
    and `None` for `NONE`;
  - from `0.3.1`: `0.4.0` for `MAJOR`, `0.4.0` for `MINOR` and `0.3.2` for `PATCH`;
  - from `0.0.0`: `0.1.0` for `MINOR`;
  - from `1.2.0-rc.1` and from `1.2.0+build.5`: `None` for `NONE`, and
    `VersionError` for `PATCH`, `MINOR` and `MAJOR`.
- AC-10 (REQ-4, REQ-8): Generated inputs complete and raise nothing but
  `CommitError` or `VersionError`.
  - The inputs are 100 000-character messages, long runs of colons, parentheses and
    `!`, many footers, and every rejected code point of REQ-12.
  - The tests use no timing assertions.
- AC-11 (REQ-8): An AST check shows that `commits.py` and `version.py` import only
  standard-library modules outside the I/O, subprocess, network, clock and
  randomness groups. `pyproject.toml` declares no dependencies. Results are frozen
  dataclasses, so assigning to a field raises `FrozenInstanceError`.
- AC-12 (REQ-9): The coverage check enforces line and branch coverage separately:
  - CI runs a script that reads the JSON coverage report and fails if line coverage
    or branch coverage of `src/releasenote` is below 90%.
  - Its tests use synthetic reports: line 95% with branch 85% fails, line 85% with
    branch 95% fails, and 90% with 90% passes.
  - It rejects missing, malformed or inconsistent data with exit code 2:
    - a missing file, invalid JSON or a non-object;
    - missing `totals` keys;
    - values that are not non-negative integers (including booleans);
    - covered counts above their totals;
    - covered plus missing counts that do not equal the totals;
    - zero statements;
    - branch measurement switched off;
    - a `percent_covered` that does not match the counts.
  - Every edge case below maps to at least one test.
- AC-13 (REQ-10, REQ-4): Each of these raises `CommitError`:
  - `feat:  x` (two spaces) and `feat:\tx`;
  - `feat(): x`, `feat(a(b)): x` and `feat( ): x`;
  - `1feat: x`, `fe at: x`, `feat_x: x` and `fëat: x`.

  Messages surrounded by blank lines parse. Mixed `\r\n`, `\r` and `\n` give the
  same result as `\n`.
- AC-14 (REQ-11, REQ-4): These messages give the following results:
  - `feat: x` followed directly by `body` on the next line raises `CommitError` for
    the body separator.
  - `feat: x`, a line of spaces, `body` parses with body `body`.
  - `feat: x`, three blank lines, `body` parses with body `body`.
  - A footer-like line directly after body text, with no blank line, stays in the
    body.
- AC-15 (REQ-12, REQ-4): Each rejected code point raises `CommitError` that names
  it, in the header, the body and a footer. The tested points are U+0000, U+0001,
  U+001B, U+007F, U+0085, U+D800, U+DFFF, U+2028, U+2029, U+202E and U+2066. A tab
  in the body and emoji in the description are accepted.
- AC-16 (REQ-13): These versions give the following results:
  - `999999999.999999999.999999999` parses.
  - `1000000000.0.0`, `0.1000000000.0`, a component of 5000 digits and a
    257-character input each raise `VersionError`.
  - `999999999.0.0` raises `VersionError` for `MAJOR`.
  - `1.999999999.0` raises `VersionError` for `MINOR`.
  - `1.2.999999999` raises `VersionError` for `PATCH`.
  - `0.999999999.0` raises `VersionError` for `MAJOR` (treated as `MINOR`).
  - `Version(1000000000, 0, 0)` and `Version(1, -1, 0)`, built directly, raise
    `VersionError` for every level.
- AC-17 (REQ-14): ADR-0013 is accepted at H2. It lists each application decision of
  REQ-14 separately from the official rules it extends or restricts, and the spec,
  plan and `docs/architecture.md` link it.
- AC-18 (REQ-15): `docs/reports/M7-reviews/` holds `001-code-reviewer.md`,
  `001-security-reviewer.md` and `001-qa-engineer.md`. A test checks that each one:
  - is valid against the packet;
  - has `Coverage: complete`;
  - has no unsanitised content.

  The progress report lists every critical and high finding with its fix or the
  human's decision.
- AC-19 (REQ-16): `docs/reports/M7-spec001-progress.md` exists:
  - It uses the report template sections.
  - It marks results [Verified] or [Assumed].
  - It records the gates, the coverage figures, the reviews and the pull request.

  `LATEST.md` links it.

## Edge cases

- Header-only message, and a message with trailing blank lines: parsed, no body or
  footers.
- Footer directly after the header without a body (`fix: x`, blank line,
  `BREAKING CHANGE: y`): footer, no body.
- Body paragraph that looks like a footer (`Note: see below` after a blank line):
  starts the footer section (ADR-0013); tested.
- Footer token with spaces other than `BREAKING CHANGE` (`Reviewed by: Z`): not a
  footer line, so it is body text or continues the previous footer.
- Multiple `BREAKING CHANGE` footers: breaking once, with the first value as the
  description.
- Mixed line endings (`\r\n`, `\r`, `\n`) in one message; U+2028 and U+2029 are
  rejected, not treated as line breaks.
- Type case: `Feat`, `FEAT` and `feat` are all `feat`. The scope keeps its case.
- Unicode in the scope and description; a non-ASCII letter in the type is rejected.
- Merge commits, `Revert "..."` subjects and fixup or squash prefixes
  (`fixup! feat: x`): invalid, so they are listed and ignored.
- `revert: x` and other unknown types are valid commits with no bump.
- Missing blank line after the header: rejected (REQ-11).
- Whitespace-only separator lines and several blank lines: accepted.
- NUL, control, surrogate, separator and bidirectional control characters: rejected
  with the code point named (REQ-12).
- Versions:
  - `0.0.0` bumps;
  - the largest components (`999999999`) parse, but bumping past them is refused;
  - oversized components and inputs give `VersionError`, not another exception;
  - a pre-release identifier made only of hyphens (`1.0.0--`) is valid per the
    grammar.
- `NONE` from a pre-release or build version returns `None` without an error.
- Empty list of messages, and a list containing only invalid messages: `NONE`.

## Open questions

- None. The decisions are in the approved M7 plan (D1–D12) and the clarifications of
  2026-12-22, and ADR-0013 records the application-specific decisions for acceptance
  at H2.

## Approval

- Status set to `Implemented` on 2026-12-25 with the owner's permission (M10 plan, Q-7). The content did not change.
- Amended by Krystian Styczeń, 2026-12-22, after the merge: "Resolve the outstanding documentation clarifications from Spec 001." Amended: REQ-7 (`NONE` for any valid version), REQ-13 and AC-16 (directly built versions). The wording now matches the merged code and tests; no behaviour changed.
- Amended by Krystian Styczeń, 2026-12-22, before H3: "Amend REQ-3 to match the implemented footer validation behaviour." Amended: REQ-3 (a malformed breaking footer is also rejected inside the footer section; which other spellings are footers, found by the fourth review) and AC-5 (the matching examples). The same message keeps the strict detection of ADR-0013 item 6: "Keep strict malformed-breaking detection as documented in ADR-0013. Do not expand the parser scope."
- Amended by Krystian Styczeń, 2026-12-22, with the H2 approval: "I approve H2, the Spec 001 implementation plan and ADR-0013." Clarifications in the same message: full-string matching for version validation, including rejection of trailing newlines; the coverage checker rejects malformed, inconsistent or missing coverage data; empty breaking-change descriptions and malformed footer tokens clarified and tested; review packet rebuilt and relevant reviews repeated after substantive fixes. Amended: REQ-2 (token start), REQ-3 (empty and malformed breaking footers, malformed tokens), REQ-6 (full-string match), AC-4, AC-5, AC-8 and AC-12; REQ-15 already requires repeated reviews after fixes through the fix-or-decide rule, made explicit in the plan.
- Approved by Krystian Styczeń, 2026-12-22: "Apply these clarifications to Spec 001. I approve H1 with these changes." The clarifications are: the 0.x policy documented as an application decision; `NONE` returns `None` even for pre-release or build versions; an explicit maximum for numeric components in parsing and increments; malformed body separators rejected and handling of NUL, invalid Unicode and control characters defined; deliberate restrictions documented apart from the official rules; D10 coverage enforced separately in CI; complete, validated and sanitised reports from all three subagents; a separate Spec 001 progress report.
