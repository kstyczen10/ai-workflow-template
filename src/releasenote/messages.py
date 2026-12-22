"""Decode the input and split it into commit messages.

Spec 002 (`specs/002-changelog-cli/`), REQ-2 and REQ-3. All rules are policies of
this application, [App] (ADR-0014).

Pure functions only: the command line reads the bytes.
"""

from __future__ import annotations

import re
from typing import Literal

MAX_INPUT_BYTES = 10_485_760  # [App] REQ-2: 10 MiB, including a byte order mark
MAX_MESSAGES = 100_000  # [App] REQ-2: non-blank messages

InputFormat = Literal["nul", "lines"]

# Runs of text between separators; empty messages never match.
_BETWEEN_NUL = re.compile("[^\0]+")
_LINE = re.compile("[^\n]+")


class InputError(ValueError):
    """Input that is too large, not valid UTF-8 or not in the chosen format."""


def decode_input(data: bytes) -> str:
    """Decode strict UTF-8 and remove one leading byte order mark (REQ-2).

    Offsets in errors are zero-based positions in `data`, including the mark.
    """
    if len(data) > MAX_INPUT_BYTES:
        raise InputError(f"input is larger than {MAX_INPUT_BYTES} bytes")
    try:
        # not "utf-8-sig": that codec reports offsets without the mark
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InputError(
            f"input is not valid UTF-8 (invalid sequence at byte {exc.start})"
        ) from None
    return text.removeprefix("\ufeff")


def split_messages(text: str, input_format: InputFormat) -> list[str]:
    """Split the text into its non-blank messages (REQ-3).

    The format is never guessed. Known limit: with "nul", messages that were written
    without NUL between them are one message (REQ-3, ADR-0014).
    """
    if input_format == "lines":
        if "\0" in text:
            raise InputError("the 'lines' format does not allow NUL; use the 'nul' format")
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        pattern = _LINE
    else:
        pattern = _BETWEEN_NUL
    messages: list[str] = []
    for match in pattern.finditer(text):
        message = match.group()
        if not message.strip(" \t\r\n"):
            continue
        if len(messages) == MAX_MESSAGES:
            raise InputError(f"input has more than {MAX_MESSAGES} messages")
        messages.append(message)
    return messages
