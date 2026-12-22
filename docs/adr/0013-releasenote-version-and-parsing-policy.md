# ADR-0013: releasenote version and parsing policy

- Status: Accepted
- Date: 2026-12-22
- Related: specs/001-commits-semver/, M7, ADR-0003

## Context

`releasenote` implements Conventional Commits 1.0.0
(https://www.conventionalcommits.org/en/v1.0.0/) and Semantic Versioning 2.0.0
(https://semver.org/spec/v2.0.0.html). Both specifications were checked on
2026-12-21. They leave several points open:

- SemVer defines no rule for bumping from a pre-release version.
- SemVer rule 4 says anything may change in `0.y.z`.
- Conventional Commits does not define revert behaviour.
- Conventional Commits says only that non-conforming commits are missed by tools.

Its footer rules can also be read in more than one way. A deterministic tool needs
one answer for each point. The demo application also needs explicit limits on
input it does not support, so that the reviewer subagents and tests can check them.

These decisions belong to this application. They are recorded here, apart from the
rules of the official specifications, so that a reader can tell which behaviour is
required by a standard and which is a choice of this project. In Spec 001 they are
the requirements marked [App].

## Decision

Policies that fill gaps in the specifications:

1. **`0.y.z` bump policy.** While the major version is `0`, a breaking change bumps
   the minor version (`0.3.1` to `0.4.0`). `feat` bumps the minor version and `fix`
   the patch version. The tool never moves to `1.0.0` by itself; a human decides
   that.
2. **Pre-release and build bases.** `parse_version` accepts and validates
   pre-release and build metadata. `next_version` returns `None` for the level
   `NONE` from any valid version. It raises `VersionError` for a release bump (`PATCH`,
   `MINOR`, `MAJOR`) from a version with a pre-release or build metadata.
3. **Types that bump.** Only `feat` (MINOR), `fix` (PATCH) and breaking changes
   (MAJOR) affect the version, as the Conventional Commits FAQ describes. Other
   types, including `perf` and `revert`, have no effect unless they are breaking.
4. **Non-conforming messages.** `analyze` lists them with their index and reason,
   and ignores them for the release level. Spec 002 adds a strict mode that fails on
   any.

Deliberate restrictions, stricter than the specifications:

5. **No `v` prefix in the core.** `parse_version` rejects `v1.2.3`; the SemVer FAQ
   says it is not a semantic version. The Spec 002 CLI may strip one leading `v`.
6. **`BREAKING CHANGE` spelling.** Only the upper-case tokens `BREAKING CHANGE` and
   `BREAKING-CHANGE`, with the `: ` separator, mark a breaking change. This is a
   strict reading of rules 12, 15 and 16. Other spellings do not mark a breaking
   change: `Breaking-Change: y` and `BREAKING CHANGE #y` are ordinary footers, and
   `breaking change: y` is not a footer line, so it is body or continuation text.
   A breaking footer with an empty description is rejected (rule 12 requires a
   description). An upper-case breaking token with a colon but without the space is
   rejected after a blank line and anywhere inside the footer section, so that a
   malformed breaking footer is not silently read as text there. Directly after body
   text, before the footer section, it is body text, like any footer-like line
   without a blank line before it (item 7). Other malformed tokens are not footers: they
   are body or continuation text.
   Known limit (Spec 001 code review): other near-miss spellings, such as
   `BREAKING CHANGE : y`, `BREAKING  CHANGE: y` or `BREAKING_CHANGE: y`, are
   knowingly not detected and are read as body or continuation text. The human
   confirmed this limit on 2026-12-22, before H3.
7. **Footer section start.** The footer section starts at the first line after the
   header that follows a blank line and is a valid footer line. Later lines that are
   not footer lines continue the previous value. A body paragraph that starts like a
   footer therefore starts the footer section.
8. **Header.** The type is ASCII letters, digits and hyphens, starting with a
   letter. The scope is non-empty, without parentheses or line breaks. The separator
   is exactly one colon and one space, and the description is non-blank.
9. **Body separator.** The header must be followed by the end of the message or a
   blank line (spaces and tabs only). Otherwise the message is rejected. Several
   blank lines are accepted.
10. **Characters.** These code points are rejected, and the error names each one:
    - NUL and the other C0 controls except tab, line feed and carriage return;
    - DEL and the C1 controls;
    - surrogate code points;
    - U+2028 and U+2029;
    - the bidirectional controls U+202A–U+202E and U+2066–U+2069.

    Line endings `\r\n` and `\r` become `\n`, and lines are split only on `\n`.
    Decoding bytes is done at the input edge (Spec 002).
11. **Numeric limits.** Major, minor and patch are at most `999999999`
    (`MAX_COMPONENT`, 9 digits). The same limit applies when parsing and when
    incrementing, and an increment past it raises `VersionError`. Version input
    longer than 256 characters is rejected. Validation matches the full string, so a
    trailing newline is rejected.

## Alternatives considered

- **MAJOR bump in `0.y.z` (`0.3.1` to `1.0.0`)**: it would release 1.0.0 because of
  a commit message. Leaving initial development is a product decision.
- **Bump from a pre-release by dropping it, or by incrementing the pre-release**:
  SemVer defines neither, so either would invent behaviour. Pre-release output is
  out of scope for M7.
- **`perf` as PATCH (Angular convention)**: not part of the specification. A project
  that wants it can change this policy with a new ADR.
- **Lenient parsing (case-insensitive `breaking change`, extra spaces, no blank
  line)**: it accepts messages that other Conventional Commits tools would read
  differently, and hides mistakes.
- **Unbounded integers**: they are correct in Python but give no fixed, testable
  limit. Very long digit strings also hit Python's integer-conversion limit,
  which raises a different error.

## Consequences

- Each behaviour is deterministic and testable. The tests name the decision they
  cover, and the edge cases in Spec 001 map to these items.
- Some messages that a lenient tool would accept are rejected or ignored. `analyze`
  reports each rejected message with a reason. The near-miss spellings of item 6 are
  not reported.
- Versions above `999999999` in any component are not supported.
- Changing any of these decisions needs a new ADR that supersedes this one, and an
  update to Spec 001 (or a later spec).
- Accepted by Krystian Styczeń on 2026-12-22 at H2 ("I approve H2, the Spec 001
  implementation plan and ADR-0013"), with the clarifications of that message
  included in items 6 and 11 before acceptance.
- Clarified on 2026-12-22 at the human's request ("Resolve the outstanding documentation
  clarifications from Spec 001"): the wording of item 6 and of the consequence about
  rejected messages. No decision and no behaviour changed.
