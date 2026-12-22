"""The command line: `python -m releasenote`.

Spec 002 (`specs/002-changelog-cli/`), REQ-1 to REQ-6 and REQ-12. All rules here are
policies of this application, [App] (ADR-0014).

This is the only module that reads input, writes output or reads the clock.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime
import enum
import re
import sys
from collections.abc import Sequence
from typing import IO, NoReturn

from releasenote.commits import Analysis, analyze
from releasenote.messages import MAX_INPUT_BYTES, InputError, decode_input, split_messages
from releasenote.rendering import group_commits, render_section
from releasenote.version import Version, VersionError, next_version, parse_version

MAX_LISTED_INVALID = 20  # REQ-5

_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

_EPILOG = """\
input formats:
  nul    full messages, each ended by NUL. Write them with -z:
           git log -z --format=%B v1.2.3..HEAD
         Without -z, several commits can be read as one, and the version and
         the changelog can be wrong without a warning.
  lines  one header per line:
           git log --format=%s v1.2.3..HEAD
         This format cannot see BREAKING CHANGE footers.

exit codes:
  0  release: the section was written to stdout
  2  usage, input, version or output error
  3  no release: no commit changes the version
  4  --strict and at least one invalid message
"""


class ExitCode(enum.IntEnum):
    """Outcome of the command (REQ-4). Python itself uses 1 for unexpected failures."""

    RELEASE = 0
    ERROR = 2
    NO_RELEASE = 3
    STRICT = 4


class _CommandError(Exception):
    """A usage, reading or writing error: one line on stderr and exit code 2."""


class _HelpRequested(Exception):
    """`--help` was given; the argument is the help text."""


class _Parser(argparse.ArgumentParser):
    """Raise instead of printing, so that all output goes through this module."""

    def error(self, message: str) -> NoReturn:
        raise _CommandError(message)

    def print_help(self, file: object = None) -> NoReturn:
        raise _HelpRequested(self.format_help())


def _parse_options(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = _Parser(
        prog="python -m releasenote",
        description="Write the Markdown changelog section of the next release to stdout.",
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    parser.add_argument("file", nargs="?", default="-", metavar="FILE", help="default: stdin")
    parser.add_argument("--current", required=True, metavar="VERSION", help="current version")
    parser.add_argument("--date", metavar="YYYY-MM-DD", help="release date (default: today, UTC)")
    parser.add_argument("--input-format", choices=("nul", "lines"), default="nul")
    parser.add_argument("--strict", action="store_true", help="fail if any message is invalid")
    return parser.parse_args(argv)


def _parse_current(text: str) -> Version:
    """Remove one leading 'v' or 'V' and validate the rest (REQ-1)."""
    try:
        return parse_version(text[1:] if text.startswith(("v", "V")) else text)
    except VersionError as exc:
        raise _CommandError(f"--current: {exc}") from None


def _check_date(text: str) -> str:
    """Accept only a calendar date in the exact form YYYY-MM-DD (REQ-6)."""
    try:
        if _DATE.fullmatch(text):  # fromisoformat alone also accepts other ISO forms
            datetime.date.fromisoformat(text)
            return text
    except ValueError:
        pass
    raise _CommandError("--date: expected a calendar date written YYYY-MM-DD")


def _today() -> str:
    return datetime.datetime.now(datetime.UTC).date().isoformat()


def _read_all(stream: IO[bytes]) -> bytes:
    """Read until the end, or at most one byte more than the limit (REQ-1, REQ-2).

    One `read` can return only a part, so files and pipes are read until an empty result.
    A terminal ends at its first end of file (known limit: not if it is non-blocking).
    """
    data = b""
    while len(data) <= MAX_INPUT_BYTES:
        chunk = stream.read(MAX_INPUT_BYTES + 1 - len(data))
        if chunk is None:  # only if another process made the stream non-blocking
            raise OSError("no data is ready (non-blocking input)")
        data += chunk
        if not chunk or stream.isatty():  # a terminal would wait for a second end of file
            break
    return data


def _read(name: str) -> bytes:
    """Read the bytes of the file, or of stdin for "-" (REQ-1)."""
    label = "stdin" if name == "-" else name
    try:
        if name != "-":
            with open(name, "rb") as file:
                return _read_all(file)
        if sys.stdin is None:
            raise OSError("it is not available")
        return _read_all(sys.stdin.buffer)
    except (OSError, ValueError) as exc:  # ValueError: impossible name or closed stream
        raise _CommandError(f"cannot read {label}: {_reason(exc)}") from None


def _reason(exc: Exception) -> str:
    return getattr(exc, "strerror", None) or str(exc)


def _close(stream: IO[str]) -> None:
    """Close a failed stream. Otherwise Python flushes it again at exit, prints
    "Exception ignored" and replaces the exit code with 120 (REQ-4)."""
    # close() flushes first and fails again, but the stream is closed anyway
    with contextlib.suppress(OSError, ValueError):
        stream.close()


def _write_stdout(text: str) -> None:
    """Write UTF-8 bytes, whatever the encoding of the console, and flush (REQ-4, REQ-12)."""
    stream = sys.stdout
    if stream is None:
        raise _CommandError("cannot write stdout: it is not available")
    data = memoryview(text.encode("utf-8"))
    try:
        while data:  # an unbuffered stream (python -u) may write only a part
            written = stream.buffer.write(data)
            if not written:
                raise OSError("no data was accepted")
            data = data[written:]
        stream.buffer.flush()
    except (OSError, ValueError) as exc:
        _close(stream)
        raise _CommandError(f"cannot write stdout: {_reason(exc)}") from None


def _printable(text: str) -> str:
    """Escape everything but printable ASCII, so input cannot control the terminal (REQ-5)."""
    return "".join(
        char if " " <= char <= "~" else char.encode("unicode_escape").decode("ascii")
        for char in text
    )


def _diagnose(kind: str, message: str) -> None:
    """Write one line to stderr. If that fails, the line is lost (REQ-4)."""
    stream = sys.stderr
    if stream is None:
        return
    try:
        stream.write(f"releasenote: {kind}: {_printable(message)}\n")
        stream.flush()
    except (OSError, ValueError):
        _close(stream)


def _report_invalid(analysis: Analysis, total: int, kind: str) -> None:
    """List the first invalid messages, numbered from 1, and their total (REQ-3, REQ-5)."""
    for index, reason in analysis.invalid[:MAX_LISTED_INVALID]:
        _diagnose(kind, f"message {index + 1}: {reason}")
    if analysis.invalid:
        _diagnose(kind, f"{len(analysis.invalid)} of {total} messages invalid")


def _run(argv: Sequence[str] | None) -> ExitCode:
    """The checks in the order of REQ-4; the first failure decides."""
    options = _parse_options(argv)
    current = _parse_current(options.current)
    release_date = None if options.date is None else _check_date(options.date)

    messages = split_messages(decode_input(_read(options.file)), options.input_format)
    analysis = analyze(messages)
    _report_invalid(analysis, len(messages), "error" if options.strict else "warning")
    if options.strict and analysis.invalid:
        return ExitCode.STRICT

    version = next_version(current, analysis.level)
    listed = sum(len(group) for _title, group in group_commits(analysis.commits))
    unlisted = len(analysis.commits) - listed
    if unlisted:
        _diagnose("note", f"{unlisted} valid commits not listed because of their type")
    if version is None:
        _diagnose("note", "no release: no commit changes the version")
        return ExitCode.NO_RELEASE

    _write_stdout(render_section(version, release_date or _today(), analysis.commits))
    return ExitCode.RELEASE


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command and return its exit code (REQ-4)."""
    try:
        try:
            return _run(argv)
        except _HelpRequested as request:
            _write_stdout(str(request))
            return ExitCode.RELEASE
    except (_CommandError, InputError, VersionError) as exc:
        _diagnose("error", str(exc))
        return ExitCode.ERROR
