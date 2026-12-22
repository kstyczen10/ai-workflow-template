"""Tests for the command line (Spec 002: AC-1 to AC-6, AC-11 to AC-13)."""

from __future__ import annotations

import datetime
import io
import os
import re
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

from releasenote import cli
from releasenote.cli import MAX_LISTED_INVALID, ExitCode, main
from releasenote.messages import MAX_INPUT_BYTES, MAX_MESSAGES

ROOT = Path(__file__).resolve().parents[1]
DATE = ["--date", "2026-12-22"]
BASE = ["--current", "1.2.3", *DATE]


class Result:
    def __init__(self, code: int, out: bytes, err: str) -> None:
        self.code, self.out, self.err = code, out, err


@pytest.fixture
def run(monkeypatch: pytest.MonkeyPatch, capsysbinary: pytest.CaptureFixture[bytes]):
    """Run `main` in-process with the given stdin bytes."""

    def call(data: bytes | str, *args: str) -> Result:
        raw = data.encode("utf-8") if isinstance(data, str) else data
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(raw)))
        code = main(list(args))
        out, err = capsysbinary.readouterr()
        return Result(code, out, err.decode("ascii").replace("\r\n", "\n"))

    return call


def process(
    args: list[str], data: bytes = b"", env: dict[str, str] | None = None, **streams: object
) -> subprocess.CompletedProcess[bytes]:
    """Run the command in a real process (exit code 120 appears only at shutdown)."""
    options: dict[str, object] = {"stdout": subprocess.PIPE, "stderr": subprocess.PIPE} | streams
    return subprocess.run(  # noqa: S603 - fixed argument list, no shell
        [sys.executable, "-m", "releasenote", *args],
        input=data,
        env={**os.environ, **(env or {})},
        timeout=60,
        check=False,
        **options,  # type: ignore[call-overload]
    )


# --- options (AC-1, AC-6) -----------------------------------------------------------------


def test_exit_code_values() -> None:
    """AC-4: the documented numbers; 1 is not used."""
    assert {c.name: c.value for c in ExitCode} == {
        "RELEASE": 0,
        "ERROR": 2,
        "NO_RELEASE": 3,
        "STRICT": 4,
    }


@pytest.mark.parametrize("current", ["1.2.3", "v1.2.3", "V1.2.3"])
def test_one_leading_v_is_removed(run, current: str) -> None:
    """AC-1."""
    result = run("feat: x", "--current", current, *DATE)
    assert (result.code, result.out) == (0, b"## [1.3.0] - 2026-12-22\n\n### Added\n\n- x\n")
    assert result.err == ""


@pytest.mark.parametrize(
    ("args", "reason"),
    [
        ([], "--current"),
        (["--current"], "expected one argument"),
        (["--current", ""], "--current: expected MAJOR.MINOR.PATCH"),
        (["--current", "vv1.2.3"], "--current: "),
        (["--current", "1.2"], "--current: expected MAJOR.MINOR.PATCH"),
        (["--current", "1.2.3\n"], "--current: "),
        (["--cur", "1.2.3"], "--current"),
        ([*BASE, "--unknown"], "unrecognized arguments: --unknown"),
        ([*BASE, "a", "b"], "unrecognized arguments: b"),
        ([*BASE, "--input-format", "auto"], "--input-format"),
        ([*BASE, "--input-format", "NUL"], "--input-format"),
        ([*BASE, "--strict=1"], "--strict"),
    ],
)
def test_wrong_options(run, args: list[str], reason: str) -> None:
    """AC-1: exit code 2, one error line, empty stdout."""
    result = run("feat: x", *args)
    assert (result.code, result.out) == (2, b"")
    assert result.err.startswith("releasenote: error: ") and reason in result.err
    assert result.err.count("\n") == 1


@pytest.mark.parametrize(
    "date",
    [
        "20261222",
        "2026-W52-2",
        "2026-02-30",
        "2025-02-29",
        "0000-01-01",
        "\uff12\uff10\uff12\uff16-12-22",
        "2026-12-22 ",
        "2026-12-22\n",
        " 2026-12-22",
        "2026-1-2",
        "",
        "today",
    ],
)
def test_wrong_dates(run, date: str) -> None:
    """AC-6."""
    result = run("feat: x", "--current", "1.2.3", "--date", date)
    assert (result.code, result.out) == (2, b"")
    assert "--date: expected a calendar date written YYYY-MM-DD" in result.err


def test_leap_day_and_zero_major(run) -> None:
    """AC-6."""
    result = run("feat!: x", "--current", "0.3.1", "--date", "2024-02-29")
    assert result.out.startswith(b"## [0.4.0] - 2024-02-29\n\n### Breaking changes\n")


def test_help(run) -> None:
    """AC-1: both formats, the footer limit of `lines`, and the full command with -z."""
    result = run("", "--help")
    text = " ".join(result.out.decode("ascii").split())
    assert (result.code, result.err) == (0, "")
    for part in (
        "nul",
        "lines",
        "BREAKING CHANGE footers",
        "git log -z --format=%B",
        "git log --format=%s",
        "Without -z",
        "--strict",
        "--date",
    ):
        assert part in text, part


def test_help_wins_over_a_missing_option(run) -> None:
    assert run("", "--strict", "--help").code == 0


# --- reading (AC-1, AC-2) -----------------------------------------------------------------


def test_stdin_dash_and_file_give_the_same_output(run, tmp_path: Path) -> None:
    """AC-1."""
    data = "feat: ünï\0fix: b\0".encode()
    path = tmp_path / "commits.bin"
    path.write_bytes(data)
    outputs = {run(data, *BASE).out, run(data, *BASE, "-").out, run(b"", *BASE, str(path)).out}
    assert len(outputs) == 1 and "ünï".encode() in outputs.pop()


def test_file_named_dash(run, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Edge case: `./-` is the file, `-` is stdin."""
    monkeypatch.chdir(tmp_path)
    Path("-").write_bytes(b"feat: from file")
    assert b"- from file" in run("feat: from stdin", *BASE, "./-").out
    assert b"- from stdin" in run("feat: from stdin", *BASE, "-").out


def test_missing_file_and_directory(run, tmp_path: Path) -> None:
    """AC-2."""
    for path in (tmp_path / "missing", tmp_path):
        result = run("", *BASE, str(path))
        assert (result.code, result.out) == (2, b"")
        assert result.err.startswith("releasenote: error: cannot read ")
        assert result.err.count("\n") == 1


def test_impossible_file_name(run) -> None:
    """A NUL in a name raises ValueError in open()."""
    result = run("", *BASE, "a\0b")
    assert (result.code, result.out) == (2, b"")
    assert re.fullmatch(r"releasenote: error: cannot read a\\x00b: [ -~]+\n", result.err)


class Endless(io.RawIOBase):
    """An input without end that counts what was read."""

    def __init__(self) -> None:
        self.count = 0

    def readable(self) -> bool:
        return True

    def readinto(self, buffer) -> int:  # type: ignore[no-untyped-def]
        buffer[:] = b"a" * len(buffer)
        self.count += len(buffer)
        return len(buffer)


def test_endless_input_is_read_up_to_the_limit(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    """AC-2: at most one byte more than the limit is requested."""
    raw = Endless()
    requested: list[int] = []

    class Reader(io.BufferedReader):
        def read(self, size: int = -1, /) -> bytes:
            requested.append(size)
            return super().read(size)

    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(Reader(raw)))
    assert main(BASE) == 2
    assert requested == [MAX_INPUT_BYTES + 1]
    assert raw.count < MAX_INPUT_BYTES + 1_000_000  # the buffer may read ahead a little
    assert "larger than 10485760 bytes" in capsys.readouterr().err


def test_file_size_boundary(run, tmp_path: Path) -> None:
    """AC-2: a file one byte too large is refused, never cut off."""
    path = tmp_path / "large.bin"
    path.write_bytes(b"feat: " + b"a" * (MAX_INPUT_BYTES - 6))
    assert run("", *BASE, str(path)).code == 0
    with path.open("ab") as file:
        file.write(b"a")
    result = run("", *BASE, str(path))
    assert (result.code, result.out) == (2, b"") and "larger than" in result.err


def test_file_read_is_bounded(run, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2: an endless file such as /dev/zero stops at the limit too."""
    requested: list[int] = []

    class File(io.BytesIO):
        def read(self, size: int | None = -1, /) -> bytes:
            requested.append(size or 0)
            return b"a" * (size or 0)

    monkeypatch.setattr(cli, "open", lambda name, mode: File(), raising=False)
    result = run("", *BASE, "endless")
    assert (result.code, result.out) == (2, b"") and "larger than" in result.err
    assert requested == [MAX_INPUT_BYTES + 1]


class Pieces(io.RawIOBase):
    """A raw stdin that delivers the given pieces; None means "no data yet"."""

    def __init__(self, *pieces: bytes | None) -> None:
        self.pieces = list(pieces)

    def readable(self) -> bool:
        return True

    def readinto(self, buffer) -> int | None:  # type: ignore[no-untyped-def]
        piece = self.pieces.pop(0) if self.pieces else b""
        if piece is None:
            return None
        buffer[: len(piece)] = piece
        return len(piece)


@pytest.mark.parametrize(
    ("pieces", "code"),
    [((None,), 2), ((b"feat: a\0", None, None), 2), ((b"feat: a\0", None), 0)],
)
def test_non_blocking_stdin_is_refused_or_read_to_the_end(
    monkeypatch: pytest.MonkeyPatch, capsysbinary, pieces: tuple[bytes | None, ...], code: int
) -> None:
    """REQ-1, REQ-2: a part of the input is never taken for all of it."""
    raw = Pieces(*pieces, b"feat!: b\0")
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BufferedReader(raw)))
    assert main(BASE) == code
    out, err = capsysbinary.readouterr()
    if code == 0:
        assert out.startswith(b"## [2.0.0]") and b"- a\n" in out
    else:
        assert out == b"" and b"cannot read stdin: no data is ready" in err


class Scripted(io.BytesIO):
    """A binary stdin with scripted `read` results; an int means "this many bytes"."""

    def __init__(self, *results: object, terminal: bool = False) -> None:
        super().__init__()
        self.results, self.terminal = list(results), terminal
        self.requested: list[int] = []

    def isatty(self) -> bool:
        return self.terminal

    def read(self, size: int | None = -1, /) -> bytes:
        self.requested.append(size or 0)
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result if isinstance(result, bytes) else b"a" * (result or size or 0)


@pytest.mark.parametrize(
    ("results", "requested"),
    [
        ((MAX_INPUT_BYTES, b"a"), [MAX_INPUT_BYTES + 1, 1]),
        ((8, None), [MAX_INPUT_BYTES + 1, MAX_INPUT_BYTES - 7]),
    ],
)
def test_limit_applies_across_partial_reads(run, monkeypatch, results, requested) -> None:
    """AC-2: together at most one byte more than the limit, and never cut off."""
    stream = Scripted(*results)
    with monkeypatch.context() as patch:
        patch.setattr(cli, "open", lambda name, mode: stream, raising=False)
        result = run("", *BASE, "name")
    assert (result.code, result.out) == (2, b"") and "larger than" in result.err
    assert stream.requested == requested


@pytest.mark.parametrize("before", [(), (b"feat: a\0",)], ids=["at-once", "after-a-part"])
def test_read_error(run, monkeypatch, before: tuple[bytes, ...]) -> None:
    """REQ-2: an error while reading, not only while opening; a part is not used."""
    stream = Scripted(*before, OSError(5, "Input/output error"))
    monkeypatch.setattr(cli, "open", lambda name, mode: stream, raising=False)
    result = run("", *BASE, "name")
    assert (result.code, result.out) == (2, b"")
    assert result.err == "releasenote: error: cannot read name: Input/output error\n"


def test_terminal_input_ends_at_the_first_end_of_file(run, monkeypatch) -> None:
    """REQ-1: no second Ctrl+D or Ctrl+Z is needed."""
    stream = Scripted(b"feat: a", terminal=True)
    monkeypatch.setattr(cli, "open", lambda name, mode: stream, raising=False)
    assert run("", *BASE, "terminal").code == 0
    assert len(stream.requested) == 1


def test_stdin_in_pieces_is_read_to_the_end(monkeypatch: pytest.MonkeyPatch, capsysbinary) -> None:
    raw = Pieces(b"feat: a", b"b\0fix", b": c")
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BufferedReader(raw)))
    assert main(BASE) == 0
    assert b"- ab\n\n### Fixed\n\n- c\n" in capsysbinary.readouterr().out


def test_missing_stdin(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    """REQ-2: a process can start without stdin."""
    monkeypatch.setattr(sys, "stdin", None)
    assert main(BASE) == 2
    assert "cannot read stdin" in capsys.readouterr().err


def test_input_at_the_size_limit(run) -> None:
    """AC-13: completes; no timing assertion."""
    result = run(b"feat: " + b"a" * (MAX_INPUT_BYTES - 6), *BASE)
    assert result.code == 0 and len(result.out) > MAX_INPUT_BYTES - 6
    assert run(b"\0" * MAX_INPUT_BYTES, *BASE).code == 3
    # every character gets longer; test_rendering.py guards against the quadratic version
    result = run(b"feat: " + b"<" * (MAX_INPUT_BYTES - 6), *BASE)
    assert result.out.count(b"&lt;") == MAX_INPUT_BYTES - 6


def test_byte_order_mark_and_offsets(run) -> None:
    """AC-2: same output with one mark; offsets in the original bytes."""
    assert run(b"\xef\xbb\xbffeat: x", *BASE).out == run(b"feat: x", *BASE).out
    assert "byte 9)" in run(b"\xef\xbb\xbffeat: \xff", *BASE).err
    assert run("feat: x".encode("utf-16"), *BASE).code == 2


# --- outcome (AC-4) -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("data", "args", "code"),
    [
        ("feat: x", BASE, 0),
        ("docs: x", BASE, 3),
        ("", BASE, 3),
        (" \n\0\0", BASE, 3),
        ("Merge x", BASE, 3),
        ("Merge x\0feat: a", [*BASE, "--strict"], 4),
        ("Merge x", [*BASE, "--strict"], 4),
        ("feat: x", [*BASE, "--strict"], 0),
        ("docs: x", [*BASE, "--strict"], 3),
        ("docs: x", ["--current", "1.2.0-rc.1", *DATE], 3),
    ],
)
def test_exit_codes(run, data: str, args: list[str], code: int) -> None:
    """AC-4: stdout is empty unless there is a release."""
    result = run(data, *args)
    assert result.code == code
    assert bool(result.out) == (code == 0)


@pytest.mark.parametrize(
    ("data", "args", "reason"),
    [
        ("feat: x", ["--current", "1.2.0-rc.1", *DATE], "cannot bump from a pre-release"),
        ("feat: x", ["--current", "1.999999999.0", *DATE], "would exceed 999999999"),
        ("a\0b", [*BASE, "--input-format", "lines"], "does not allow NUL"),
        ("docs: a\0" * (MAX_MESSAGES + 1), BASE, "more than 100000 messages"),
    ],
)
def test_input_and_version_errors(run, data: str, args: list[str], reason: str) -> None:
    """AC-2, AC-4: exit code 2 for the right reason, in one line."""
    result = run(data, *args)
    assert (result.code, result.out) == (2, b"")
    assert reason in result.err and result.err.count("\n") == 1


def test_strict_has_no_effect_on_valid_commits(run) -> None:
    """Edge case: the same output and diagnostics."""
    lenient, strict = (run("feat: x\0docs: y", *BASE, *extra) for extra in ([], ["--strict"]))
    assert (lenient.code, lenient.out, lenient.err) == (strict.code, strict.out, strict.err)


def test_merge_and_revert_subjects_are_invalid(run) -> None:
    """Edge case: they fail for different reasons."""
    data = "Merge branch 'x'\0Revert \"feat: x\"\0fix: a"
    result = run(data, *BASE)
    assert result.code == 0 and result.out.endswith(b"### Fixed\n\n- a\n")
    lines = result.err.splitlines()
    assert "message 1: header has no ':'" in lines[0] and "message 2: invalid type" in lines[1]
    assert lines[2].endswith("2 of 3 messages invalid") and len(lines) == 3
    assert run(data, *BASE, "--strict").code == 4


@pytest.mark.parametrize(
    ("data", "args", "reason"),
    [
        # wrong option before unreadable input
        (b"\xff", ["--current", "x"], "--current"),
        (b"\xff", ["--current", "1.2.3", "--date", "x"], "--date"),
        # decoding before strict mode
        (b"Merge x\0\xff", [*BASE, "--strict"], "UTF-8"),
    ],
)
def test_first_failure_decides(run, data: bytes, args: list[str], reason: str) -> None:
    """AC-4: options, then reading and decoding, then strict mode."""
    result = run(data, *args)
    assert result.code == 2 and reason in result.err


def test_strict_is_checked_before_the_version(run) -> None:
    """AC-4: strict mode gives 4 although the version calculation would give 2."""
    result = run("Merge x\0feat: a", "--current", "1.2.0-rc.1", *DATE, "--strict")
    assert result.code == 4 and "pre-release" not in result.err


# --- diagnostics (AC-3, AC-5) -------------------------------------------------------------


def test_warning_names_number_and_reason(run) -> None:
    """AC-5."""
    result = run("Merge x\0fix: a", *BASE)
    assert result.out.endswith(b"### Fixed\n\n- a\n")
    assert result.err == (
        "releasenote: warning: message 1: header has no ':' after the type "
        "(expected 'type(scope)!: text')\n"
        "releasenote: warning: 1 of 2 messages invalid\n"
    )


def test_strict_reports_errors(run) -> None:
    """AC-5: the same lines as errors."""
    lenient = run("Merge x\0fix: a", *BASE).err
    assert run("Merge x\0fix: a", *BASE, "--strict").err == lenient.replace("warning", "error")


@pytest.mark.parametrize(
    ("data", "args", "numbers"),
    [
        ("\0 \n\0Merge x\0\0fix: a\0Merge y\0", [], ["1", "3"]),
        ("\n\nMerge x\n", ["--input-format", "lines"], ["1"]),
        ("feat: a\n\nBREAKING CHANGE: b\n", ["--input-format", "lines"], ["2"]),
    ],
)
def test_numbers_are_one_based_after_blank_messages(
    run, data: str, args: list[str], numbers: list[str]
) -> None:
    """AC-3; edge cases: blank messages first, a footer in `lines` format."""
    assert re.findall(r"message (\d+):", run(data, *BASE, *args).err) == numbers


@pytest.mark.parametrize(("count", "listed"), [(1, 1), (20, 20), (21, 20), (25, 20)])
def test_only_the_first_invalid_messages_are_listed(run, count: int, listed: int) -> None:
    """AC-5."""
    assert MAX_LISTED_INVALID == 20
    err = run("Merge x\0" * count, *BASE).err
    assert re.findall(r"message (\d+):", err) == [str(n) for n in range(1, listed + 1)]
    assert f"{count} of {count} messages invalid\n" in err


def test_unlisted_commits_are_counted(run) -> None:
    """AC-5: with and without a release; not for breaking commits."""
    line = "releasenote: note: 2 valid commits not listed because of their type\n"
    assert run("docs: a\0chore: b\0feat: c\0docs!: d", *BASE).err == line
    assert run("docs: a\0chore: b", *BASE).err == (
        line + "releasenote: note: no release: no commit changes the version\n"
    )
    assert run("feat: c", *BASE).err == ""


def test_diagnostics_are_printable_ascii(run) -> None:
    """AC-5: input, file names and options cannot control the terminal."""
    hostile = "\x1b[31m\x7f\u202e\U0001f600\udcff\n\r"
    for result, count in (
        (run("f\U0001f600: x", *BASE), 3),
        (run("", *BASE, f"missing{hostile}"), 1),
        (run("", *BASE, f"--{hostile}"), 1),
        (run("", *BASE, "--input-format", hostile), 1),
        (run("", "--current", hostile), 1),
    ):
        assert result.err and re.fullmatch(r"[ -~\n]+", result.err), result.err
        assert result.err.count("\n") == count
    assert "\\x1b" in run("", *BASE, f"missing{hostile}").err


def test_line_feed_in_a_name_cannot_forge_a_line(run) -> None:
    """AC-5."""
    result = run("", *BASE, "missing\nreleasenote: note: forged")
    assert result.code == 2 and result.err.count("\n") == 1
    assert "missing\\nreleasenote: note: forged" in result.err


# --- known limit: missing -z (REQ-3, AC-3) ------------------------------------------------


@pytest.mark.parametrize(
    ("messages", "with_nul", "without_nul"),
    [
        (
            ["fix: a\n", "feat!: b\n"],
            (0, "## [2.0.0]", ["- b", "- a"]),
            (0, "## [1.2.4]", ["- a"]),  # the breaking change is lost
        ),
        (
            ["docs: a\n", "feat: b\n"],
            (0, "## [1.3.0]", ["- b"]),
            (3, "", []),  # the release is lost
        ),
        (
            ["fix: a\n", "feat: b\n\nBREAKING CHANGE: c\n"],
            (0, "## [2.0.0]", ["- b", "  - c", "- a"]),
            (0, "## [2.0.0]", ["- a", "  - c"]),  # the wrong commit is breaking
        ),
        (
            ["docs: a\n", "Merge x\n\nBREAKING CHANGE: c\n"],
            (3, "", []),
            (0, "## [2.0.0]", ["- a", "  - c"]),  # the level is too high
        ),
    ],
)
def test_missing_z_is_a_known_ambiguity(run, messages, with_nul, without_nul) -> None:
    """AC-3: messages without NUL are one commit when blank lines separate them.

    This documents a limit, not a wish: `git log --format=%B` without -z loses the
    boundaries, nothing warns, and --strict does not help. No format is guessed.
    """

    def outcome(result: Result) -> tuple[int, str, list[str]]:
        lines = result.out.decode("utf-8").splitlines()
        heading = lines[0].split(" - ")[0] if lines else ""
        return result.code, heading, [ln for ln in lines if ln.lstrip().startswith("- ")]

    assert outcome(run("\0".join(messages) + "\0", *BASE)) == with_nul
    joined = "\n".join(messages)
    for args in (BASE, [*BASE, "--strict"]):
        result = run(joined, *args)
        assert outcome(result) == without_nul
        assert result.err == (DOCS_ONLY if without_nul[0] == 3 else "")  # no hint at all


DOCS_ONLY = (
    "releasenote: note: 1 valid commits not listed because of their type\n"
    "releasenote: note: no release: no commit changes the version\n"
)


def test_missing_z_without_blank_lines_is_one_invalid_message(run) -> None:
    """AC-3."""
    result = run("fix: a\nfeat: b", *BASE)
    assert result.code == 3 and "1 of 1 messages invalid" in result.err
    assert run("fix: a\nfeat: b", *BASE, "--strict").code == 4


# --- date and determinism (AC-12) ---------------------------------------------------------


def test_default_date_is_today_in_utc(run, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-1: the clock is asked for UTC."""
    zones: list[object] = []

    class Clock(datetime.datetime):
        @classmethod
        def now(cls, tz: datetime.tzinfo | None = None) -> datetime.datetime:
            zones.append(tz)
            return datetime.datetime(2031, 1, 2, 23, 59, tzinfo=tz)

    monkeypatch.setattr(cli.datetime, "datetime", Clock)
    assert run("feat: x", "--current", "1.2.3").out.startswith(b"## [1.3.0] - 2031-01-02\n")
    assert zones == [datetime.UTC]


def test_clock_is_not_read_with_a_date_or_without_a_release(run, monkeypatch) -> None:
    """AC-12."""

    def fail(*args: object) -> None:
        raise AssertionError("the clock was read")

    clock = type("Clock", (datetime.datetime,), {"now": fail, "utcnow": fail, "today": fail})
    day = type("Day", (datetime.date,), {"today": fail})
    monkeypatch.setattr(cli.datetime, "datetime", clock)
    monkeypatch.setattr(cli.datetime, "date", day)
    with pytest.raises(AssertionError, match="clock"):
        main(["--current", "1.2.3", str(ROOT / "tests/fixtures/changelog/one-feature.txt")])
    assert run("feat: x", *BASE).code == 0
    assert run("docs: x", "--current", "1.2.3").code == 3


def test_output_bytes_do_not_depend_on_the_environment() -> None:
    """AC-12: real processes with other encodings, time zones and hash seeds."""
    data = "feat(ü): ✓ 10\u00a0km\0fix: b\r\n\0docs: c".encode()
    environments = [
        {},
        {"PYTHONIOENCODING": "cp1250", "TZ": "Pacific/Kiritimati", "PYTHONHASHSEED": "1"},
        {"PYTHONIOENCODING": "utf-16", "LC_ALL": "C", "PYTHONHASHSEED": "2"},
        {"PYTHONUNBUFFERED": "1", "COLUMNS": "20"},
    ]
    results = [process(BASE, data, env) for env in environments]
    assert {(r.returncode, r.stdout) for r in results} == {
        (
            0,
            "## [1.3.0] - 2026-12-22\n\n### Added\n\n- **ü:** ✓ 10 km\n\n"
            "### Fixed\n\n- b\n".encode(),
        )
    }


def test_module_entry_point(monkeypatch: pytest.MonkeyPatch, capsysbinary) -> None:
    """REQ-1: `python -m releasenote` exits with the code of `main`."""
    monkeypatch.setattr(sys, "argv", ["releasenote", *BASE])
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"docs: x")))
    with pytest.raises(SystemExit) as caught:
        runpy.run_module("releasenote", run_name="__main__")
    assert caught.value.code == 3


# --- output errors, in-process (AC-4) -----------------------------------------------------


class Broken(io.RawIOBase):
    """A stream that fails on write, or accepts only a few bytes per call."""

    def __init__(self, step: int | None = None) -> None:
        self.step = step
        self.data = b""

    def writable(self) -> bool:
        return True

    def write(self, data) -> int | None:  # type: ignore[no-untyped-def]
        if self.step is None:
            raise OSError(28, "No space left on device")
        part = bytes(data)[: self.step]
        self.data += part
        return len(part)


@pytest.mark.parametrize("args", [BASE, ["--help"]])
@pytest.mark.parametrize("buffered", [True, False])
def test_failing_stdout(monkeypatch, run, args: list[str], buffered: bool) -> None:
    """AC-4: an error at the flush (buffered) or at the write; the stream ends closed."""
    raw = Broken()
    stream = io.TextIOWrapper(io.BufferedWriter(raw) if buffered else raw)
    with monkeypatch.context() as patch:
        patch.setattr(sys, "stdout", stream)
        result = run("feat: x", *args)
    assert result.code == 2
    assert result.err == "releasenote: error: cannot write stdout: No space left on device\n"
    assert stream.closed


def test_partial_writes_are_completed(monkeypatch, run) -> None:
    """REQ-4: `python -u` gives an unbuffered stream that may write only a part."""
    expected = run("feat: x", *BASE).out
    raw = Broken(step=7)
    with monkeypatch.context() as patch:
        patch.setattr(sys, "stdout", io.TextIOWrapper(raw))
        assert run("feat: x", *BASE).code == 0
        assert raw.data == expected


@pytest.mark.parametrize("accepted", [0, None])
def test_stdout_that_accepts_nothing(monkeypatch, run, accepted: int | None) -> None:
    """REQ-4: no endless loop when a write makes no progress (None: non-blocking)."""

    class Stuck(Broken):
        calls = 0

        def write(self, data) -> int | None:  # type: ignore[no-untyped-def]
            self.calls += 1
            assert self.calls == 1, "the write was repeated without progress"
            return accepted

    with monkeypatch.context() as patch:
        patch.setattr(sys, "stdout", io.TextIOWrapper(Stuck()))
        result = run("feat: x", *BASE)
    assert result.code == 2
    assert result.err == "releasenote: error: cannot write stdout: no data was accepted\n"


@pytest.mark.parametrize("args", [BASE, ["--help"]])
def test_missing_and_closed_stdout(monkeypatch, run, args: list[str]) -> None:
    """AC-4."""
    closed = io.TextIOWrapper(io.BytesIO())
    closed.close()
    for stream in (None, closed):
        with monkeypatch.context() as patch:
            patch.setattr(sys, "stdout", stream)
            result = run("feat: x", *args)
        assert result.code == 2
        assert result.err.startswith("releasenote: error: cannot write stdout")
        assert result.err.count("\n") == 1


@pytest.mark.parametrize("kind", ["none", "failing", "closed"])
def test_stderr_failure_keeps_the_exit_code(monkeypatch, run, kind: str) -> None:
    """AC-4, P-2: the diagnostics are lost, the outcome is not."""
    for data, args, code in (
        ("Merge x\0feat: a", BASE, 0),
        ("feat: a", ["--current", "x"], 2),
        ("docs: a", BASE, 3),
        ("Merge x", [*BASE, "--strict"], 4),
    ):
        stream = None if kind == "none" else io.TextIOWrapper(io.BufferedWriter(Broken()))
        if kind == "closed":
            stream = io.TextIOWrapper(io.BytesIO())
            stream.close()
        with monkeypatch.context() as patch:
            patch.setattr(sys, "stderr", stream)
            result = run(data, *args)
        assert result.code == code
        assert bool(result.out) == (code == 0)


# --- output errors, real processes (AC-4) -------------------------------------------------

SMALL = b"feat: x"
LARGE = b"feat: " + b"x" * 200_000


@pytest.fixture
def dead_pipe():
    """The write end of a pipe whose reader has gone."""
    read_end, write_end = os.pipe()
    os.close(read_end)
    yield write_end
    os.close(write_end)


@pytest.mark.parametrize("unbuffered", ["", "1"])
@pytest.mark.parametrize(
    ("args", "data"),
    [(BASE, SMALL), (BASE, LARGE), (["--help"], b"")],
    ids=["small", "large", "help"],
)
def test_reader_of_stdout_has_gone(dead_pipe: int, args, data: bytes, unbuffered: str) -> None:
    """AC-4: 2, not Python's 120, and one line without a traceback."""
    result = process(args, data, {"PYTHONUNBUFFERED": unbuffered}, stdout=dead_pipe)
    assert result.returncode == 2, result.stderr
    assert re.fullmatch(rb"releasenote: error: cannot write stdout: [ -~]+\r?\n", result.stderr), (
        result.stderr
    )


@pytest.mark.parametrize(
    ("data", "args", "code"),
    [
        (b"Merge x\0feat: a", BASE, 0),
        (b"feat: a", ["--current", "x"], 2),
        (b"docs: a", BASE, 3),
        (b"Merge x", [*BASE, "--strict"], 4),
    ],
)
def test_reader_of_stderr_has_gone(dead_pipe: int, data: bytes, args, code: int) -> None:
    """AC-4: the exit code of the outcome, not 120."""
    result = process(args, data, stderr=dead_pipe)
    assert result.returncode == code
    assert bool(result.stdout) == (code == 0)


@pytest.mark.parametrize("args", [BASE, ["--help"]])
def test_readers_of_both_outputs_have_gone(dead_pipe: int, args: list[str]) -> None:
    """AC-4: 2, not 120, although nothing can be reported."""
    assert process(args, SMALL, stdout=dead_pipe, stderr=dead_pipe).returncode == 2


@pytest.mark.skipif(not Path("/dev/full").exists(), reason="/dev/full exists on Linux only")
@pytest.mark.parametrize("args", [BASE, ["--help"]])
def test_full_disk(args: list[str]) -> None:
    """AC-4: a real write error that appears at the flush."""
    with open("/dev/full", "wb") as full:
        result = process(args, SMALL, stdout=full)
    assert result.returncode == 2
    assert re.fullmatch(rb"releasenote: error: cannot write stdout: [ -~]+\n", result.stderr)


NO_STDOUT = rb"releasenote: error: cannot write stdout: it is not available\n"
SECTION = rb"## \[1\.3\.0\] - 2026-12-22\n\n### Added\n\n- x\n"


@pytest.mark.skipif(os.name != "posix", reason="needs a POSIX shell to close descriptors")
@pytest.mark.parametrize(
    ("args", "redirect", "code", "out", "err"),
    [
        (BASE, ">&-", 2, rb"", NO_STDOUT),
        (["--help"], ">&-", 2, rb"", NO_STDOUT),
        (BASE, "2>&-", 0, SECTION, rb""),
        (BASE, "<&-", 2, rb"", rb"releasenote: error: cannot read stdin: it is not available\n"),
    ],
    ids=["stdout", "stdout-help", "stderr", "stdin"],
)
def test_descriptor_closed_at_start(
    args: list[str], redirect: str, code: int, out: bytes, err: bytes
) -> None:
    """AC-4: a process that starts without one of its standard streams."""
    script = f'exec "$0" -m releasenote {" ".join(args)} {redirect}'
    result = subprocess.run(  # noqa: S603 - fixed script, no user input
        ["/bin/sh", "-c", script, sys.executable],
        input=SMALL,
        capture_output=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == code, result.stderr
    assert re.fullmatch(out, result.stdout) and re.fullmatch(err, result.stderr), result


# --- user documentation (AC-11) -----------------------------------------------------------


def assert_meanings(codes: dict[int, str]) -> None:
    """The documented meaning of every exit code."""
    assert set(codes) == {int(code) for code in ExitCode}
    assert codes[ExitCode.RELEASE].lower().startswith("release")
    assert codes[ExitCode.ERROR].lower() == "usage, input, version or output error"
    assert codes[ExitCode.NO_RELEASE].lower().startswith("no release")
    assert "--strict" in codes[ExitCode.STRICT]


def test_help_explains_the_exit_codes(run) -> None:
    """AC-11."""
    text = run("", "--help").out.decode("ascii").split("exit codes:")[1]
    assert_meanings({int(n): meaning for n, meaning in re.findall(r"^  (\d+)  (.+)$", text, re.M)})


def test_documentation_matches_the_code() -> None:
    """AC-11: exit codes, limits, formats and known limits."""
    text = (ROOT / "docs" / "releasenote.md").read_text(encoding="utf-8")
    rows = dict(re.findall(r"^\| (\d+) \| (.+) \|$", text, re.M))
    assert_meanings({int(code): meaning for code, meaning in rows.items()})
    assert f"{MAX_INPUT_BYTES} bytes" in text
    assert f"{MAX_MESSAGES} messages" in text
    assert f"first {MAX_LISTED_INVALID} invalid messages" in text
    for part in (
        "`nul`",
        "`lines`",
        "git log -z --format=%B",
        "git log --format=%s",
        "### Always use `-z`",
        "`@name`",
        "Bare URLs",
        "`GH-123`",
        "U+200D",
        "999999999",
        "`#123`",
        "`:tada:`",
        "`[ ]`",
        "`$a$`",
        "e-mail",
    ):
        assert part in text, part
