# Plan 002: Markdown changelog and command-line interface

- Status: Implemented
- Feature: 002-changelog-cli
- Spec: [spec.md](spec.md)

## Approach

Two pure modules and one thin command-line module, standard library only. Spec 001
code is used through its public API and is not changed (REQ-13).

```text
bytes -> decode_input -> split_messages -> analyze -> next_version -> render_section -> bytes
         messages.py     messages.py      Spec 001    Spec 001        rendering.py
cli.py: options, reading, clock, diagnostics, writing, exit code
```

| Module | May import | I/O or clock |
|---|---|---|
| `messages.py` | `__future__`, `re`, `typing` | none |
| `rendering.py` | `__future__`, `re`, `collections.abc`, `releasenote.commits`, `releasenote.version` | none |
| `cli.py` | `__future__`, `argparse`, `contextlib`, `datetime`, `enum`, `re`, `sys`, `typing`, `collections.abc` and the four `releasenote` modules | the only one |
| `__main__.py` | `sys`, `releasenote.cli` | calls `sys.exit(main())` |

### Public interfaces

```python
# messages.py
MAX_INPUT_BYTES = 10_485_760
MAX_MESSAGES = 100_000
InputFormat = Literal["nul", "lines"]


class InputError(ValueError): ...


def decode_input(data: bytes) -> str: ...
def split_messages(text: str, input_format: InputFormat) -> list[str]: ...


# rendering.py
def escape_text(text: str) -> str: ...
def group_commits(commits: Iterable[Commit]) -> tuple[tuple[str, tuple[Commit, ...]], ...]: ...
def render_section(version: Version, release_date: str, commits: Iterable[Commit]) -> str: ...


# cli.py
MAX_LISTED_INVALID = 20


class ExitCode(enum.IntEnum):
    RELEASE = 0
    ERROR = 2
    NO_RELEASE = 3
    STRICT = 4


def main(argv: Sequence[str] | None = None) -> int: ...
```

The names stay in their modules; `releasenote/__init__.py` keeps only `__version__`.

### `messages.py` (REQ-2, REQ-3)

1. `decode_input` refuses more than `MAX_INPUT_BYTES` bytes, then decodes the whole input
   as strict UTF-8 and removes one leading U+FEFF. Decoding with the mark still in place
   makes `UnicodeDecodeError.start` the offset in the original bytes. The
   `utf-8-sig` codec is not used, because it reports offsets without the mark.
2. `split_messages` iterates over the text between separators, skips blank messages,
   and raises `InputError` at message 100 001. It does not build a list of all pieces
   first, so an input of only separators uses little memory. For `lines` it refuses NUL
   and first turns `\r\n` and `\r` into `\n`.
3. The result contains no blank messages, so the index from `analyze` plus 1 is the
   message number of REQ-3.

### `rendering.py` (REQ-6 to REQ-10, REQ-12)

`escape_text` has three steps, each one linear pass:

1. Replace each run of the fixed whitespace set with one space and trim (an explicit
   character class, never `\s`).
2. Translate with one table: a backslash or an entity for each REQ-9 character, and
   `\[U+XXXX\]` for each REQ-10 character. This uses a regular expression, because
   `str.translate` needs quadratic time when most characters get longer (measured: 40 s
   for 10 MiB of `<`, about 2 s now).
3. At the start only: a backslash before `#`, `+`, `-` or `=`, or before the `.` or `)`
   after leading ASCII digits (`[0-9]`, never `\d`).

`group_commits` returns the non-empty groups in the fixed order. The renderer uses it,
and the command uses it to count unlisted commits. `render_section` builds the text with
`\n` and one final `\n`. It expects a date that `cli.py` has already validated.

### `cli.py` (REQ-1, REQ-2, REQ-4 to REQ-6, REQ-12)

`main` runs these steps in order, and the first failure decides the code:

1. **Options.** An `ArgumentParser` subclass with `allow_abbrev=False`. Its `error`
   raises an internal exception instead of printing, so user text never reaches the
   terminal unescaped. Its `print_help` hands the help text to the output function of
   step 7. Then `--current` (one `v` or `V` removed, `parse_version`) and `--date` (shape
   `[0-9]{4}-[0-9]{2}-[0-9]{2}`, then `date.fromisoformat`) are checked.
2. **Read** at most `MAX_INPUT_BYTES + 1` bytes from the file or `sys.stdin.buffer`. A
   missing stdin and any `OSError` are input errors. Both are read in a loop, and a
   non-blocking input without data is an input error. A terminal ends at its first end of file
   (review rounds 1 to 3).
3. **Decode and split.**
4. **`analyze`**, then the diagnostics for invalid messages. With `--strict` and at least
   one invalid message: code 4.
5. **`next_version`**. A `VersionError` gives code 2; `None` gives code 3. The line for
   unlisted commits is written in both the release and the "no release" case.
6. **Date**: `--date`, otherwise `datetime.now(UTC).date()`, through one small function
   that tests replace.
7. **Write** the UTF-8 bytes to `sys.stdout.buffer` and flush. Code 0 only after the
   flush. With `python -u` this stream is unbuffered and may write only a part, so the
   write is repeated until everything is written (added during implementation).

Output errors (REQ-4), as measured on Windows with Python 3.12 and 3.13:

| Handling of a stdout whose reader has gone (small output) | Exit code | Extra message |
|---|---|---|
| no explicit flush | 120 | "Exception ignored" |
| flush, catch the error, return 2 | 120 | "Exception ignored" |
| flush, catch the error, close stdout, return 2 | 2 | none |

So the output function catches `OSError` and `ValueError`, closes the stream while
ignoring a second error, and reports code 2. A stream that is `None` is the same error.
The function for stderr also closes the failed stream, but the exit code is kept.

Diagnostics go through one function that writes every character outside U+0020 to U+007E
as an escape sequence.

Ctrl+C is not a known error of REQ-4 and keeps Python's default behaviour.

## Changes

| File | Change | Requirements |
|---|---|---|
| `src/releasenote/messages.py` | create: limits, `InputError`, `decode_input`, `split_messages` | REQ-2, REQ-3, REQ-13 |
| `src/releasenote/rendering.py` | create: `escape_text`, `group_commits`, `render_section` | REQ-6, REQ-7, REQ-8, REQ-9, REQ-10, REQ-12, REQ-13 |
| `src/releasenote/cli.py` | create: `ExitCode`, `main` | REQ-1, REQ-2, REQ-4, REQ-5, REQ-6, REQ-12, REQ-13 |
| `src/releasenote/__main__.py` | create: entry point for `python -m releasenote` | REQ-1 |
| `tests/test_messages.py`, `tests/test_rendering.py`, `tests/test_cli.py` | create | REQ-1 to REQ-12, REQ-14 |
| `tests/test_purity.py` | modify: add the new modules, with a separate allowlist for `cli.py` and `__main__.py`; existing checks stay | REQ-13 |
| `tests/fixtures/changelog/expected-section.md` | create: complete expected output of one mixed example | REQ-12 |
| `tests/fixtures/changelog/hostile-texts.json` | create: synthetic hostile texts, ASCII with `\u` escapes | REQ-9, REQ-10, REQ-16 |
| `docs/releasenote.md` | create: user documentation | REQ-11, REQ-17 |
| `README.md`, `docs/architecture.md` | modify: link the user documentation; module table | REQ-17 |
| `docs/adr/0014-changelog-rendering-and-cli-policy.md` | create (Accepted at H2, 2026-12-22) | REQ-1 to REQ-12 |
| `tests/framework/test_agents.py` | modify: check the Spec 002 review reports too | REQ-15 |
| `docs/reports/M7-reviews/002-{code-reviewer,security-reviewer,qa-engineer}.md` | create: sanitised reports | REQ-15 |
| `docs/reports/M7-demo-application.md`, `docs/reports/LATEST.md`, `docs/roadmap.md` | create or modify: final M7 report and status | REQ-16, REQ-17 |

Not changed: `commits.py`, `version.py`, `.claude/`, `.github/`, `pyproject.toml`,
`uv.lock`, `.pre-commit-config.yaml`, `AGENTS.md`, `CLAUDE.md`,
`scripts/check_coverage.py`. If one of these turns out to need a change, work stops and
the human is asked.

## Decisions

- ADR-0014 (`docs/adr/0014-changelog-rendering-and-cli-policy.md`, Accepted at H2) records the
  [App] policies of the spec: Q-1 to Q-10 and the clarifications of H1.
- P-1: two pure modules (`messages.py`, `rendering.py`) instead of one. Input handling
  and rendering have no common code, and each has its own reviewable purpose.
- P-2: a failure to write to stderr does not change the exit code. The outcome is still
  correct, and a script that closes stderr has chosen not to see diagnostics.
- P-3: escaping stays the same inside bare URLs, even if the renderer check shows that
  GitHub links such an address with the escape in it. Exact text is more important than
  automatic links, and detecting URLs would copy renderer rules. The result is
  documented.
- P-4: the renderer check runs as soon as `escape_text` is finished, so that a finding
  can still change the design. Q-11 approved sending the texts once. If the escaping or
  the fixture changes afterwards, the check is repeated with the synthetic fixture only.
- No new dependency.
- Changed during implementation: the rendering module is `rendering.py` with `tests/test_rendering.py`, not
  `changelog` as first planned. The synthetic M6 review sample `missing-tests.diff` creates files with the
  `changelog` names, and its test requires that they do not exist. The M6 sample stays unchanged.

## Test strategy

Tests come before the code. Each test names its acceptance criterion.

| AC | Tests | Cases |
|---|---|---|
| AC-1 | `test_cli.py`: options, help | prefixes `v` and `V`; every wrong option of AC-1; stdin, `-` and file give equal bytes; help text |
| AC-2 | `test_messages.py`: limits, offsets; `test_cli.py`: reading | exact limit and one more, with the mark counted; an endless stream that records how much was read; 100 000 and 100 001 messages; offsets 6, 9, 6 and 0; missing file, directory |
| AC-3 | `test_messages.py`: splitting; `test_cli.py`: numbers | all inputs of AC-3 in both formats; numbers after skipped blank messages; the missing `-z` ambiguity in `test_cli.py::test_missing_z_is_a_known_ambiguity`, each input with and without NUL |
| AC-4 | `test_cli.py`: outcome table; output errors | every code; the order of checks with inputs that fail two checks; output errors as described below |
| AC-5 | `test_cli.py`: diagnostics | one, 20, 21 and 25 invalid messages; unlisted count; printable ASCII for an emoji type, an escape character in a file name and in an unknown option |
| AC-6 | `test_cli.py`: dates; `test_rendering.py`: heading | valid leap day; every invalid date of AC-6 |
| AC-7, AC-8 | `test_rendering.py`: groups, items | all cases of AC-7 and AC-8; several breaking footers; a breaking `chore` |
| AC-9 | `test_rendering.py`: escaping, whitespace | all cases of AC-9; all pairs and triples of the 35 characters (42 875 triples); each whitespace character; the set compared with Python over all code points |
| AC-10 | `test_rendering.py`: Unicode | each listed character in all three places; neighbours of each range; the two lists do not overlap |
| AC-11 | `test_cli.py`: documentation | the exit codes, limits and formats in `docs/releasenote.md` equal the constants in the code |
| AC-12 | `test_cli.py`: determinism; golden file | real processes with a cp1250 stdout and a changed time zone; a clock that fails when read; `expected-section.md` byte for byte |
| AC-13 | `test_purity.py` | allowlists per module; no `open` or `print` in pure modules; `dependencies` empty; input at the size limit |
| AC-14 | `scripts/check_coverage.py`; the edge-case table below | 90% each on 3.12 and 3.13 |
| AC-15 | `tests/framework/test_agents.py` | three reports valid, complete and sanitised |
| AC-16 | renderer check; M7 report | see "Independent verification" |
| AC-17 | link check, `git diff main`, manual review | protected files unchanged |

### Output error tests (AC-4)

- **In-process**, for coverage: stand-in streams that fail on write, on flush and on
  close, and streams that are `None`.
- **Real processes**, because the exit code 120 only appears when Python shuts down: the
  child gets a pipe whose read end was closed before it started, so no sleeping is
  needed. Outputs below and above the buffer size, for the section and for `--help`; the
  same for stderr with codes 0, 2, 3 and 4.
- `/dev/full` and a process started without stdout run on Linux only and are skipped on
  Windows. Until CI has run them, they are reported as NOT VERIFIED.

### Edge cases (AC-14)

| Edge case in the spec | Test file |
|---|---|
| Empty input; only blank messages | `test_cli.py` |
| One message with and without a trailing NUL; `\r\n` in messages | `test_messages.py` |
| Byte order mark not at the start | `test_rendering.py` |
| UTF-16 input; invalid bytes after a byte order mark | `test_messages.py` |
| A file named `-` | `test_cli.py` |
| `BREAKING CHANGE` in `lines` format; merge commits and `Revert "..."` | `test_cli.py` |
| Blank messages before an invalid one | `test_cli.py` |
| Several messages without NUL, separated by blank lines | `test_cli.py` |
| Scope with `:`, `*`, `[` or surrounding spaces | `test_rendering.py` |
| Description of only punctuation, only digits, or `1.`; final backslash | `test_rendering.py` |
| Breaking value of only non-breaking spaces; such spaces inside a text | `test_rendering.py` |
| Long description | `test_rendering.py` |
| Version bump above the numeric limit | `test_cli.py` |
| stdout closed, full disk, no stdout; stderr closed | `test_cli.py` |
| `--strict` with only valid commits | `test_cli.py` |

### Independent verification (REQ-16)

1. Before use, check GitHub's documentation for the Markdown API endpoint and its modes.
2. Render `hostile-texts.json` with `render_section` and send only that result with
   `gh api`. The fixture contains synthetic texts only. No repository content, commit
   message, path or secret is sent. The call uses the owner's existing `gh` login, and
   the permission prompt stays in place.
3. Inspect the returned HTML with a small script in the scratch folder: only the expected
   headings, lists and bold scopes may appear, and the visible text must equal the
   normalised input. Automatic links, mentions and bare URLs with escaped characters are
   recorded separately (REQ-11).
4. Record the texts, date, renderer and result in the M7 report. If the call is denied or
   fails, the report says NOT VERIFIED with the reason; no other service is used instead.

### Other checks

- **Mutations** on a temporary copy: each escaped character, each boundary of both
  character lists, limits off by one, `<` and `<=`, group order, message number without
  the `+ 1`, offset without the mark, a missing flush, a missing close, the order of the
  checks, local time instead of UTC, `[0-9]` replaced by `\d`.
- **Gates**: all commands of `AGENTS.md` on Python 3.12 and 3.13, the coverage check, the
  settings and workflow schemas, links.
- **Reviews** (REQ-15): build the packet, run all three subagents, validate and sanitise
  the reports; rebuild and repeat after substantive fixes.

## Risks and rollback

- **Escaping misses a construct.** Mitigation: property tests, the renderer check and the
  security review.
- **stdout behaviour differs on Linux.** The table above was measured on Windows only. CI
  runs the same process tests on Linux before the merge.
- **Users forget `-z`.** The input becomes one message. Without blank lines between the
  commits it is invalid and gives a warning. With blank lines, Spec 001 can accept it as
  one valid commit: later commits become body text or footers and are lost without a
  warning, and the version can be wrong, even with `--strict` and exit code 0. For
  example, `fix: a`, a blank line and `feat!: b` give a patch release. This is not
  detected, because any detection would be a guess. Mitigation: the help text and the
  user documentation say that `-z` is required and show the full command. Regression
  tests document the behaviour.
- **Memory.** An input at the limit is held as bytes, text and messages at the same time.
  The size limit bounds this. Measured peaks for 10 MiB on Windows, Python 3.12: 752 MiB
  for one message of two million short footers, 270 MiB or less for the other cases tried.
- Rollback: revert the Spec 002 pull request. No data, settings or dependencies change.

## Approval

- Status set to `Implemented` on 2026-12-25 with the owner's permission (M10 plan, Q-7). The content did not change.
- Approved by Krystian Styczeń, 2026-12-22: "I approve H2, including decisions P-1 through P-4, with one correction identified during independent verification." The correction: forgetting `-z` does not always give an invalid message (see Risks and rollback). The same message asks for regression tests of this ambiguity, no heuristic format detection and no change to Spec 001 behaviour.
