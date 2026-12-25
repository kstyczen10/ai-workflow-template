# Spec 002: Markdown changelog and command-line interface

- Status: Implemented
- Feature: 002-changelog-cli
- Owner: Krystian Styczeń
- Related: M7 (roadmap), ADR-0003, ADR-0013, ADR-0014, Spec 001 (`specs/001-commits-semver/`), CommonMark 0.31.2 (https://spec.commonmark.org/0.31.2/), GitHub Flavored Markdown (https://github.github.com/gfm/), Keep a Changelog 1.1.0 (https://keepachangelog.com/en/1.1.0/)

## Problem

Spec 001 can parse commit messages and compute the next version, but nobody can use
it: nothing reads input, writes a changelog or offers a command. Commit messages are
also untrusted text. Copied unescaped into Markdown, they can inject links, images,
HTML or headings into a published changelog.

## Goals

- One command turns commit messages from a file or stdin into a Markdown changelog
  section for the next version.
- Commit text always appears as plain text in the rendered changelog.
- The same input, version and date give the same bytes on every platform and
  supported Python version.
- Scripts can tell the outcomes apart by exit code.
- Nothing is dropped without a message on stderr.

## Non-goals

- Running `git` or any subprocess, network access, configuration files.
- Editing an existing `CHANGELOG.md` or writing any file. The command writes to
  stdout only.
- Links to commits, comparisons or issues, authors, and commit hashes.
- An `Unreleased` section, custom templates, or other output formats.
- Reconciling reverts: `revert` has no defined meaning (Spec 001), so a reverted
  feature is still listed.
- An installed `releasenote` command and Docker packaging (M8).
- Changes to the behaviour of Spec 001.

## Requirements

Labels: **[CM n]** is a section of CommonMark 0.31.2, **[GFM]** GitHub Flavored
Markdown, **[KaC]** Keep a Changelog 1.1.0. **[App]** marks a policy of this
application. ADR-0014 (accepted at H2) records the [App] policies.

Command line and input:

- REQ-1: [App] The command is
  `python -m releasenote --current VERSION [--date YYYY-MM-DD] [--input-format {nul,lines}] [--strict] [FILE]`.
  - `FILE` is the input file. Without it, or with `-`, the command reads stdin until
    its end.
  - `--current` is required. One leading `v` or `V` is removed, then
    `parse_version` validates the rest (ADR-0013 item 5).
  - `--date` is the release date. The default is the current date in UTC.
  - `--input-format` is `nul` (default) or `lines` (REQ-3).
  - `--strict` fails if any message is invalid (REQ-5).
  - `--help` prints usage and exits with 0. Abbreviated options are rejected.
- REQ-2: [App] Input is read as bytes and is limited:
  - The limit is 10 MiB (10 485 760 bytes). At most one byte more is read, so an
    endless input stops too.
  - Input is read until its end, also if it arrives in parts. If another process made it
    non-blocking and no data is ready, that is an input error. A terminal ends at its
    first end of file (Ctrl+D, or Ctrl+Z and Enter on Windows).
  - The bytes must be valid UTF-8. One leading byte order mark is removed after
    decoding. Nothing is replaced or guessed.
  - At most 100 000 non-blank messages are accepted.
  - A violation is an input error (exit code 2). The message names the limit, or the
    byte offset where the first invalid sequence starts.
  - Byte offsets are zero-based positions in the original input bytes. A leading byte
    order mark counts: its three bytes are offsets 0 to 2, and the first byte after
    it is offset 3. The byte order mark also counts towards the size limit.
- REQ-3: [App] The input format is explicit and never detected from the content:
  - `nul`: messages are separated or terminated by NUL, as `git log -z --format=%B`
    writes them. Input without NUL is one message.
  - `lines`: each line is one message that consists of a header only, as
    `git log --format=%s` writes them. `\r\n` and `\r` count as `\n`. A NUL in this
    format is an input error.
  - Messages that contain only spaces, tabs and line breaks are blank and are skipped
    first. The remaining messages, valid and invalid, are then numbered from 1 in input
    order. Every message number in a diagnostic is this number. It is not a line
    number of the input, and blank messages do not count.
  - The help text says that `lines` cannot see `BREAKING CHANGE` footers.
  - Known limit: `nul` input that was written without `-z` cannot be recognised.
    Messages that follow each other without NUL are one message. If blank lines
    separate them, Spec 001 can accept them as one valid commit: the later headers
    become body text or footers, their changes are missing from the changelog, and the
    release level can be too low or too high. There is no warning, `--strict` does not
    help, and the exit code can be 0. The command does not guess (no heuristic
    detection). The help text and the user documentation say that `-z` is required.

Outcome and errors:

- REQ-4: [App] The exit code gives the outcome:

  | Code | Meaning | stdout |
  |---|---|---|
  | 0 | Release: the changelog section was written | the section |
  | 2 | Usage, input, version or output error | empty, or incomplete after a write error |
  | 3 | No release: no commit changes the version | empty |
  | 4 | `--strict` and at least one invalid message | empty |

  - Code 1 is never returned on purpose. Python uses it for an unexpected failure.
  - The checks run in this order: options, reading and decoding, strict mode, version
    calculation, "no release". The first failure decides the code.
  - A pre-release or build version as `--current` gives code 2 if a release is due,
    and code 3 if not (ADR-0013 item 2).
  - Known errors never show a traceback.
  - Code 0 is returned only after stdout was written and flushed without an error. Any
    failure to write or flush stdout gives code 2 and one line on stderr. This covers
    a missing or closed stdout, a full disk, a reader that has gone, and an error that
    only appears when buffered output is flushed. It also applies to `--help`.
  - After such a failure, Python must not flush the stream again at exit: that would
    replace the code with 120 and print a message.
  - A failure to write to stderr is ignored: the diagnostics are lost, and the exit
    code stays the one of the outcome.
- REQ-5: [App] Messages are parsed with `analyze` of Spec 001. Diagnostics go to
  stderr:
  - Without `--strict`, each invalid message gives a warning with its number and
    reason, and is ignored for the version and the changelog.
  - With `--strict`, the same lines are errors, and the exit code is 4.
  - Only the first 20 invalid messages are listed, followed by the total number.
  - One line gives the number of valid commits that are not listed in the changelog
    because of their type (REQ-7).
  - Diagnostics are printable ASCII. Every other character is written as an escape
    sequence, so input cannot control the terminal.

Changelog content:

- REQ-6: [KaC; App for the details] The section starts with the heading
  `## [X.Y.Z] - YYYY-MM-DD`. `X.Y.Z` is `next_version(current, level)` without a `v`.
  The date must be exactly `YYYY-MM-DD` in ASCII digits and a real calendar date.
- REQ-7: [KaC for "Added" and "Fixed"; App for the rest] Commits are grouped in this
  fixed order, and an empty group has no heading:
  - `### Breaking changes`: every breaking commit, whatever its type;
  - `### Added`: other commits of type `feat`;
  - `### Fixed`: other commits of type `fix`.

  Each commit appears once. Other types are not listed unless they are breaking.
  Within a group, commits keep the input order. Duplicates are kept.
- REQ-8: [App] A commit is one list item: `- **scope:** description`, or
  `- description` without a scope.
  - Under a breaking commit, each footer that marks a breaking change (Spec 001
    REQ-3) adds an indented item `  - value`, in message order.
  - Bodies and other footers are not included.

Safety and predictable output:

- REQ-9: [CM 2.4; App for the character set] Scope, description and breaking values
  are untrusted text and are escaped before they are written. In the rendered page
  they are plain text and cannot create any element, except as listed in REQ-11.
  - Whitespace is exactly this fixed set: U+0009 (tab), U+000A, U+000D, U+0020
    (space), U+00A0 (no-break space), U+1680, U+2000 to U+200A, U+202F (narrow no-break
    space), U+205F and U+3000 (ideographic space). It is the Unicode `White_Space`
    property without the characters that Spec 001 REQ-12 rejects.
  - Each run of these characters becomes one U+0020, and leading and trailing runs are
    removed. Non-breaking spaces are not kept, so `10<U+00A0>km` becomes `10 km`. A
    breaking value that is empty after this adds no nested item.
  - Whitespace is normalised first, so the rules for the start of a text apply to the
    normalised text.
  - A backslash is put before each of these characters wherever it occurs: `\`, the
    backtick, `[`, `]`, `|` and `$`.
  - `<`, `>`, `&`, `*`, `_` and `~` are written as the entities `&lt;`, `&gt;`, `&amp;`,
    `&#42;`, `&#95;` and `&#126;` [CM 2.5]. A backslash is not enough for them: GitHub
    takes a backslash after a bare URL as part of the address, and the character after it
    can then be active.
  - At the start of a text, a backslash is also put before `#`, `+`, `-` and `=`,
    and before the `.` or `)` that follows leading ASCII digits.
  - Other punctuation stays unescaped, so the source stays readable.
- REQ-10: [App] Apart from whitespace (REQ-9), Unicode text is kept as it is, without
  NFC or other normalisation. Invisible characters that can mislead a reader are written
  visibly as `\[U+XXXX\]`:
  - U+00AD, U+034F, U+061C, U+180E, U+200B, U+200E, U+200F, U+2060 to U+2064, U+206A to
    U+206F, U+FEFF, U+FFF9 to U+FFFB, the tag characters U+E0000 to U+E007F, and the
    variation selectors U+E0100 to U+E01EF.
  - U+200C, U+200D and the variation selectors U+FE00 to U+FE0F are kept, because some
    scripts and emoji need them.
  - The two lists (whitespace and invisible characters) do not overlap. Both are fixed
    in the code and do not depend on the Unicode version of Python. Spec 001 REQ-12 already rejects control characters and bidirectional
    overrides.
  - Known limit: characters that look blank or are invisible but are neither whitespace nor
    in this list, such as U+2800, U+3164 and U+180B, are kept unchanged.
- REQ-11: [App, known limits] Escaping stops Markdown and HTML syntax. It does not stop
  what a renderer adds to plain text afterwards. The renderer check of REQ-16 confirmed
  these cases on GitHub, unless marked otherwise:
  - Bare URLs and e-mail addresses become links [GFM]. In a bare URL, the escape
    of a character such as `_` or `&` can be shown and be part of the address, so that
    link is wrong.
  - An item that starts with `[ ]` or `[x]` becomes a disabled checkbox.
  - Text between dollar signs, such as `$a$`, is shown as maths.
  - Emoji codes such as `:tada:` become emoji. `@name` and `#123` can become mentions and
    references in the context of a repository (not covered by the check).

  The user documentation names these limits and tells the user to review the text before
  publishing it in a place that sends notifications, such as release notes.
- REQ-12: [App] The output is deterministic:
  - It is UTF-8 without a byte order mark and uses `\n` line endings on every
    platform, whatever the locale or console encoding.
  - One blank line separates headings and lists. The output ends with exactly one
    `\n`, and no line has trailing whitespace.
  - The clock is read only when `--date` is missing. The locale, the time zone and
    environment variables have no effect on the section.

Architecture and quality:

- REQ-13: [App] The code uses the public API of Spec 001 (`analyze`, `Commit`,
  `Footer`, `BREAKING_TOKENS`, `BumpLevel`, `parse_version`, `next_version`) and does
  not parse commits or versions a second time.
  - Splitting, escaping and rendering are pure functions with no I/O and no clock.
    Only the command-line module reads input, writes output and reads the clock.
  - Standard library only: no runtime dependencies, network or subprocess.
  - Processing time grows linearly with input size.
- REQ-14: Line coverage and branch coverage of `src/releasenote` are each at least
  90%, checked by the existing CI step. Every edge case below has a test.
- REQ-15: All three reviewer subagents review this feature on a review packet, under
  the rules of Spec 001 REQ-15. Reports are stored as
  `docs/reports/M7-reviews/002-<agent>.md`. Substantive fixes after a round lead to a
  new packet and a repeated review. Every critical or high finding is fixed, or the
  human's decision is recorded.
- REQ-16: Independent verification, separate from the author's tests:
  - The escaping is checked against a real renderer. A fixed set of synthetic hostile
    texts is rendered, and the resulting HTML is inspected for unwanted elements.
    The result is recorded in the M7 report.
  - Only synthetic test fixtures, written for this check, may be sent to an external
    renderer. Private repository content, real commit messages and secrets are never
    sent.
  - Every verification that could not be completed is listed in the M7 report as NOT
    VERIFIED, with the reason.
  - An independent review of the pull request takes place before the human merges.
- REQ-17: The user documentation covers usage, both input formats, exit codes, limits
  and the known limits of REQ-11. The final M7 report, `LATEST.md` and the roadmap are
  updated. All M0–M6 controls and approval gates stay unchanged.

## Acceptance criteria

- AC-1 (REQ-1): Options behave as specified:
  - `--current v1.2.3`, `V1.2.3` and `1.2.3` give the same output.
  - A missing `--current`, `vv1.2.3`, `1.2`, `--cur 1.2.3`, an unknown option and two
    `FILE` arguments give exit code 2 and empty stdout.
  - No `FILE`, `-` and a file with the same bytes give the same output.
  - `--help` exits with 0 and names both input formats and the footer limit of `lines`.
- AC-2 (REQ-2): Input limits and decoding:
  - Input of exactly 10 485 760 bytes is accepted; one byte more gives exit code 2.
    An endless stream is read only up to the limit plus one byte.
  - 100 000 messages are accepted; 100 001 give exit code 2.
  - `b"feat: \xff"` gives exit code 2 and names offset 6. The same bytes after a byte
    order mark name offset 9. The incomplete sequence in `b"feat: \xe2\x82"` names
    offset 6. UTF-16 input with a byte order mark names offset 0.
  - Input with and without one leading byte order mark gives the same output.
  - A missing file and a directory give exit code 2 without a traceback.
  - Input in parts gives the same output as in one piece. A read error or missing data
    after a first part gives exit code 2, never a section made from that part.
- AC-3 (REQ-3): Splitting:
  - `a\0b\0`, `a\0b` and `\0a\0\0b\0` give the messages `a` and `b`.
  - In `nul` format, a message with a body and footers stays one message.
  - In `lines` format, `feat: a\r\n\r\nfix: b\n` gives two messages. A NUL gives exit
    code 2.
  - Without NUL in `nul` format, `fix: a\nfeat: b` is one invalid message, reported on
    stderr.
  - Regression tests document the known limit of REQ-3 for `nul` input without NUL, also
    with `--strict` and without a warning: `fix: a\n\nfeat!: b\n` gives a patch release
    that lists only `a`; `docs: a\n\nfeat: b\n` gives exit code 3; and
    `fix: a\n\nfeat: b\n\nBREAKING CHANGE: c\n` gives a breaking change for `a`. The same
    messages with NUL between them give the right level.
  - `\0 \n\0Merge x\0\0fix: a\0Merge y\0` gives the messages 1 to 3; the diagnostics
    name messages 1 and 3. In `lines` format, `\n\nMerge x\n` names message 1.
- AC-4 (REQ-4): Exit codes and their order:
  - `feat: x` gives 0; `docs: x`, empty input and only invalid messages give 3.
  - An invalid message with `--strict` gives 4, also when no release is due.
  - `--current 1.2.0-rc.1` gives 2 for `feat: x` and 3 for `docs: x`.
  - `--current 1.999999999.0` with `feat: x` gives 2.
  - stdout is empty for 2, 3 and 4, except after a write error.
  - Each of these gives exit code 2, one error line and no traceback or "Exception
    ignored" message, in a real process: a missing stdout, a stdout whose reader has
    gone with an output smaller than the buffer and with one larger than it, and, on
    Linux, `/dev/full`. The same holds for `--help`.
  - A closed stderr does not change exit codes 0, 2, 3 and 4.
- AC-5 (REQ-5): Diagnostics:
  - `Merge x`, NUL, `fix: a` gives a warning that names message 1 and the reason, and
    a section with `a`.
  - 25 invalid messages give 20 listed lines and the total 25.
  - `docs: a` and `chore: b` next to `feat: c` give a line with the number 2.
  - An invalid type with an emoji, and a file name with an escape character, appear
    on stderr in printable ASCII only.
- AC-6 (REQ-6): The heading and date:
  - `1.2.3`, `feat: x` and `2026-12-22` give `## [1.3.0] - 2026-12-22`.
  - `0.3.1` and `feat!: x` give `## [0.4.0] - ...`.
  - `20261222`, `2026-W52-2`, `2026-02-30`, `2026-12-22` with full-width digits, and a
    trailing space give exit code 2.
- AC-7 (REQ-7): Grouping:
  - `fix: a`, `feat: b`, `chore!: c`, `feat!: d` give "Breaking changes" with `c` and
    `d`, "Added" with `b` and "Fixed" with `a`, in this order.
  - Only `fix` commits give only the "Fixed" group.
  - `perf: x` and `revert: y` are not listed.
  - Two equal messages give two items. Order in a group equals the input order.
- AC-8 (REQ-8): Items:
  - `feat(api): add x` gives `- **api:** add x`.
  - `fix(api)!: drop y` with the footers `BREAKING CHANGE: one`, `BREAKING CHANGE #no`
    and `BREAKING-CHANGE: two` gives the item and two nested items, `one` and `two`.
  - `feat!: x` without a footer gives no nested item.
- AC-9 (REQ-9): Escaping:
  - `[a](http://x)`, `![a](b)`, `<script>`, `<!-- x`, `&lt;`, `` `a` ``, `*a*`, `_a_`,
    `~~a~~`, `a | b`, `$a$` and `a\` keep every character visible after rendering,
    except as listed in REQ-11.
  - Texts that start with `# a`, `- a`, `+ a`, `> a`, `1. a`, `1) a`, `---`, `===` and
    `[ ] a` do not start a Markdown block (REQ-11 for the checkbox on GitHub).
  - A property test over all pairs and triples of ASCII punctuation, a letter, a digit
    and a space shows that undoing the escapes gives the original text after
    whitespace normalisation, and that no character of the REQ-9 list is left unescaped.
  - A breaking value over several lines, also with `## x` on its own line, gives one
    line of output.
  - `add x.y (beta), fix #12!` is unchanged.
  - Tags, comments, angle links and entities directly after a bare URL or a `www.` address
    stay text, in the test suite and in the renderer check of REQ-16. So do `*`, `_` and
    `~` at the end of one or two bare URLs, with and without punctuation after them.
  - Each character of the whitespace set, alone, repeated and mixed, becomes one space
    between two words and disappears at both ends. U+200B, U+2060 and U+FEFF are not
    treated as whitespace.
  - The set equals the characters that Python calls whitespace and Spec 001 accepts,
    checked over all code points.
  - A no-break space before `# x` in a breaking value gives `\# x`.
- AC-10 (REQ-10): Unicode:
  - `ünïcode ✓`, combining characters, an emoji sequence with U+200D and Persian text
    with U+200C are unchanged.
  - Every listed character is written as `\[U+XXXX\]`, in the scope, the description
    and a breaking value. The characters next to each listed range are unchanged.
- AC-11 (REQ-11, REQ-17): The user documentation names the automatic links, mentions,
  issue references and emoji codes, both input formats, every exit code and every
  limit. A test compares the exit codes and limits with the code.
- AC-12 (REQ-12): Two runs with the same input and date give identical bytes. Tests
  cover a cp1250 stdout, a changed locale and time zone, and a clock that fails if it
  is read although `--date` is given. A golden file fixes the complete output of one
  mixed example.
- AC-13 (REQ-13): The AST check of Spec 001 covers the new modules: the pure module
  imports only allowed modules, the command-line module has its own allowlist, and
  neither uses subprocess or network modules. `dependencies` is empty. Inputs at the
  size limit complete, without timing assertions.
- AC-14 (REQ-14): `scripts/check_coverage.py` passes with the 90% thresholds on Python
  3.12 and 3.13, locally and in CI. Each edge case maps to a test in the plan.
- AC-15 (REQ-15): The three reports `002-<agent>.md` are complete, valid against their
  packet and sanitised, checked by a test. The M7 report lists every critical and high
  finding with its resolution.
- AC-16 (REQ-16): The M7 report records the rendered hostile texts, the renderer, the
  date and the result, or says why the check was not completed. The texts are a
  fixture file in the repository, and nothing else is sent. The pull request has an
  independent review before the merge.
- AC-17 (REQ-17): The final M7 report has all sections of the template. `git diff`
  shows no change to `.claude/`, `uv.lock`, `.pre-commit-config.yaml` or the CI
  workflow, unless the human approved it in the plan.

## Edge cases

- Empty input, and input of only blank messages: exit code 3.
- A single message without a trailing NUL, and with one.
- NUL-separated messages with `\r\n` line endings.
- A byte order mark that is not at the start: written as `\[U+FEFF\]`.
- UTF-16 files, which Windows PowerShell 5.1 creates with `>`: rejected as invalid
  UTF-8.
- A file named `-`: read as `./-`.
- `BREAKING CHANGE` in `lines` format: an invalid line, reported as a warning.
- Several messages without NUL, separated by blank lines: read as one commit, without a
  warning (known limit of REQ-3).
- A scope that contains `:`, `*`, `[` or surrounding spaces.
- A description that is only punctuation, only digits, or `1.`.
- A description that ends with a backslash.
- A breaking value that contains only non-breaking spaces: no nested item.
- Non-breaking, narrow and ideographic spaces inside a text: one ordinary space.
- Invalid bytes after a byte order mark: the offset includes the mark.
- Blank messages before an invalid one: not counted in its number.
- A long description: not wrapped and not shortened.
- Merge commits and `Revert "..."` subjects: invalid messages with a warning.
- A version bump that exceeds the numeric limit: exit code 2.
- stdout closed by the reader (`| head`), a full disk, or no stdout at all: exit code 2,
  no traceback, also when the error appears only at the flush.
- stderr closed: the exit code does not change.
- `--strict` with only valid commits: no effect.

## Open questions

None open. The human accepted every recommendation below at H1 (2026-12-22), with the
clarifications recorded under Approval.

- Q-1: Input format. Recommended: explicit `--input-format`, default `nul`. This changes
  the idea in the M7 plan (D13) to detect the format from the content. Detection would
  read the output of `git log --format=%B` without `-z` as one header per line and lose
  breaking changes. An explicit format does not make a missing `-z` visible either
  (known limit of REQ-3).
- Q-2: Groups. Recommended: "Breaking changes", "Added", "Fixed"; other types are not
  listed but counted on stderr. Alternative: also list `perf` and others under
  "Changed".
- Q-3: Breaking commits. Recommended: listed once, under "Breaking changes", with every
  breaking footer as a nested item.
- Q-4: Exit codes. Recommended: 0, 2, 3 and 4. The M7 plan had no separate code for
  strict mode.
- Q-5: Limits. Recommended: 10 MiB, 100 000 messages, 20 listed invalid messages.
- Q-6: Default date. Recommended: today in UTC. Alternative: make `--date` required.
- Q-7: Escaping. Recommended: the readable set of REQ-9. Alternative: escape all ASCII
  punctuation, which is simpler to prove but hard to read (`x\.y \(beta\)`).
- Q-8: Invisible characters. Recommended: make them visible (REQ-10). Alternatives: keep
  them, or reject the message.
- Q-9: Automatic links and mentions. Recommended: a documented limit (REQ-11).
  Preventing them needs inserted invisible characters or code formatting.
- Q-10: Command. Recommended: `python -m releasenote` only, with no change to
  `pyproject.toml`. Alternative: also add a `releasenote` console script.
- Q-11: Independent renderer check. Recommended: send only the synthetic hostile texts
  once to GitHub's Markdown API with `gh api`, outside the test suite and CI. The
  alternative is a CommonMark parser as a new development dependency. Both need
  approval.

## Approval

- Status set to `Implemented` on 2026-12-25 with the owner's permission (M10 plan, Q-7). The content did not change.
- Approved by Krystian Styczeń, 2026-12-22: "I approve H1 for Spec 002 and accept the recommendations Q-1 through Q-11, with the following clarifications". The clarifications are included above:
  - Unicode whitespace normalisation is defined explicitly, including non-breaking spaces (REQ-9, AC-9).
  - Invalid message numbers are one-based after blank messages have been skipped (REQ-3, AC-3).
  - Output errors, including buffered stdout flush failures, give the documented exit code without a traceback (REQ-4, AC-4).
  - UTF-8 error offsets refer to the original input bytes, including a leading byte order mark (REQ-2, AC-2).
  - Only synthetic fixtures may go to an external renderer, never private repository content or secrets (REQ-16, AC-16).
  - Verification that could not be completed is documented (REQ-16, AC-16).
- Added by the agent while finalising, confirmed by the human at H2 (2026-12-22): a stderr failure does not change the exit code (REQ-4); blank-looking characters outside both lists are kept (REQ-10); an escaped bare URL may be linked wrongly (REQ-11, replacing the unverified sentence "A bare URL shows its real target").
- Amended at H2, 2026-12-22, at the human's request: REQ-3, AC-3, the edge cases and Q-1 now describe what happens when `-z` is missing. The earlier text said that such input never gives a wrong version; that is only true without blank lines between the messages. "Do not introduce heuristic format detection or change Spec 001 behavior."
- Amended after the renderer check (T-7), 2026-12-22: GitHub turns `[ ]`, `[x]` and `$a$` into a checkbox and maths although they are escaped. The human was asked and chose "Document as known limits": the escaping rules stay, and REQ-11 and AC-9 name the exceptions.
- Amended after review round 1, 2026-12-22: the security reviewer found that a backslash after a bare URL does not protect `<` and `&` on GitHub, and a synthetic renderer check confirmed it. The human was asked and chose "Entities for `<` `>` `&` only" (REQ-9) and "Extend the list" (REQ-10: U+034F, U+206A to U+206F, U+E0100 to U+E01EF).
- Amended after review round 2, 2026-12-22: between two bare URLs, `*`, `_` and `~` with a backslash could still give italics or strikethrough on GitHub (found by two reviewers, confirmed with synthetic texts). The human was asked and chose "Entities for * _ ~ too", although it makes underscores in the source harder to read (REQ-9, AC-9; this replaces part of Q-7).
- Clarified after review round 3, 2026-12-22, and approved by the human at H3 the same day: REQ-2 and AC-2 describe how input in parts, non-blocking input and terminals are read, as implemented after review rounds 1 and 2.
