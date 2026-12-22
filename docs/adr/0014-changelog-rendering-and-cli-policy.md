# ADR-0014: Changelog rendering and command-line policy

- Status: Accepted
- Date: 2026-12-22
- Related: specs/002-changelog-cli/, M7, ADR-0003, ADR-0013

## Context

Spec 002 adds a Markdown changelog and a command to `releasenote`. Keep a Changelog
1.1.0 gives the heading form and the group names "Added" and "Fixed". CommonMark
0.31.2 says that a backslash before ASCII punctuation makes it literal. Neither says
how to handle untrusted commit text, input formats, limits, dates or exit codes.

Facts that shaped the decisions (checked on 2026-12-21 and 2026-12-22):

- `git log -z --format=%B` ends each message with NUL. Without `-z`, message
  boundaries cannot be recovered from the text. Several messages separated by blank
  lines can even form one valid commit under ADR-0013: `fix: a`, a blank line and
  `feat!: b` parse as one `fix` commit.
- On Windows, piped stdout uses the code page (cp1250 here) and translates line
  endings when it is written as text.
- When a small output fails only at the flush, catching the error is not enough:
  Python flushes stdout again at exit, prints "Exception ignored" and exits with 120.
  `argparse --help` behaves the same way, and a closed stderr also gives 120. Closing
  the failed stream inside the handler gives the intended code. Tested on Windows with
  Python 3.12 and 3.13; Linux is tested in CI during implementation.
- Python's `str.isspace` depends on its Unicode version and includes characters that
  Spec 001 rejects.
- `date.fromisoformat` also accepts `20261222` and `2026-W52-2`.

## Decision

These are policies of this application, not rules of a standard. In Spec 002 they are
the requirements marked [App].

1. **Explicit input format.** `--input-format nul` (default) or `lines`. The format is
   never detected from the content, because a wrong guess can lose breaking changes
   without an error.
2. **Message numbers.** Blank messages are skipped first; the remaining ones are
   numbered from 1. Diagnostics use only this number.
3. **Input limits.** 10 MiB and 100 000 non-blank messages. Input is strict UTF-8, and
   one leading byte order mark is removed after decoding. Error offsets are zero-based
   positions in the original bytes, including that mark.
4. **Exit codes.** 0 release, 2 usage, input, version or output error, 3 no release, 4
   strict mode with invalid messages. Code 1 is left to Python for unexpected failures.
5. **Output errors.** Output is written as bytes and flushed before success is
   reported. Any stdout failure gives code 2 and one error line, and the failed stream
   is closed so that Python cannot flush it again. A stderr failure loses the
   diagnostics but does not change the code.
6. **Content.** The groups are "Breaking changes", "Added" and "Fixed", in this order.
   Each commit is listed once. Every breaking footer is a nested item. Other types are
   not listed but are counted on stderr.
7. **Escaping.** Characters that can start Markdown structure get a backslash. `<`, `>`,
   `&`, `*`, `_` and `~` become entities, because GitHub takes a backslash after a bare
   URL as part of the address and can leave them active. Other punctuation stays readable. The rules are in Spec 002 REQ-9.
8. **Whitespace.** A fixed set of 20 whitespace characters, including the non-breaking
   spaces U+00A0 and U+202F, is collapsed to single ordinary spaces.
9. **Invisible characters.** A fixed list is written visibly as `[U+XXXX]` (Spec 002
   REQ-10). U+200C, U+200D and U+FE00 to U+FE0F are kept, because some scripts and emoji
   need them. No other Unicode normalisation is done.
10. **Date.** `--date` must be exactly `YYYY-MM-DD`. The default is today in UTC, read
    only when `--date` is missing.
11. **Command.** `python -m releasenote`, without a console script.

Known limits, accepted and documented for users:

- `nul` input that was written without `-z` is not recognised. Later commits can be read
  as the body or footers of the first one. They are then lost without a warning, and the
  release level can be too low or too high, also in strict mode.
- Escaping does not stop what a renderer adds to plain text after parsing the Markdown.
  Confirmed on GitHub with synthetic texts (2026-12-22): bare URLs and e-mail addresses
  become links, `:tada:` becomes an emoji, an item starting with `[ ]` or `[x]` becomes a
  disabled checkbox, and `$a$` is shown as maths. `@name` and `#123` can also be linked.
- A bare URL that contains an escaped character, such as `_` or `&`, is linked with the
  escape on GitHub, so that link is wrong.
- Characters that look blank or are invisible but are in neither fixed list, such as
  U+2800, U+3164 and U+180B, are kept.

## Alternatives considered

- **Detect the input format**: convenient, but `git log --format=%B` without `-z` would
  be read as one header per line, and breaking footers would be lost.
- **Exit code 2 for strict mode**: a script could not tell a bad commit message from a
  wrong option.
- **A backslash for every character**: the first version did this. The security review
  found, and a renderer check confirmed, that commit text with a tag directly after a
  bare URL gave real HTML on GitHub. The human approved the change (2026-12-22).
- **Entities for `<`, `>` and `&` only**: the second version. `*`, `_` and `~` at the end
  of two bare URLs could still give italics or strikethrough. The human preferred to
  close this gap, although `snake&#95;case` is harder to read in the source (2026-12-22).
- **Entities for the remaining characters too**: no renderer check showed a need.
- **Escape all ASCII punctuation**: simpler to prove, but `x\.y \(beta\)` is hard to read
  in the source file.
- **Keep non-breaking spaces**: preserves the author's typography, but two entries that
  look the same would differ in bytes, and a value of only such spaces would give an
  empty item.
- **Remove invisible characters, or reject the message**: removal hides what was in the
  history, and rejection would drop a change from the changelog.
- **`str.isspace` for whitespace**: the result could change with the Python version.
- **Redirect the stdout descriptor to the null device after a failure** (the pattern in
  the Python documentation): works, but needs `os`. Closing the stream has the same
  effect.
- **Insert invisible characters to stop checkboxes and maths**: the changelog would
  contain hidden characters, which item 9 makes visible everywhere else. The human
  chose to document the limit (2026-12-22).
- **A Markdown library**: a runtime dependency, which ADR-0003 excludes.

## Consequences

- The same input, version and date give the same bytes on every platform.
- Names with underscores are harder to read in the Markdown source, but not in the
  rendered page.
- Users of `git log` must pass `-z`, or choose `lines` and accept that footers are not
  seen. A missing `-z` can give a wrong version without an error, so the help text and
  the documentation state the full command. Regression tests document this.
- Non-breaking spaces in commit messages do not survive into the changelog.
- A new Unicode whitespace or invisible character needs a change to the fixed lists.
- Changing any of these decisions needs a new ADR and an update to Spec 002.
- Accepted by Krystian Styczeń on 2026-12-22 at H2 ("I approve H2, including decisions P-1
  through P-4, with one correction identified during independent verification"). The
  correction, about input written without `-z`, was included before acceptance.
