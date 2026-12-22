"""Tests for releasenote.messages (Spec 002: REQ-2, REQ-3; AC-2, AC-3)."""

from __future__ import annotations

import pytest

from releasenote.messages import (
    MAX_INPUT_BYTES,
    MAX_MESSAGES,
    InputError,
    decode_input,
    split_messages,
)

BOM = b"\xef\xbb\xbf"


def test_limits_are_the_documented_values() -> None:
    """AC-2: 10 MiB and 100 000 messages."""
    assert MAX_INPUT_BYTES == 10 * 1024 * 1024 == 10_485_760
    assert MAX_MESSAGES == 100_000


def test_input_size_boundary() -> None:
    """AC-2: exactly the limit is accepted, one byte more is refused."""
    assert len(decode_input(b"a" * MAX_INPUT_BYTES)) == MAX_INPUT_BYTES
    with pytest.raises(InputError, match="10485760 bytes"):
        decode_input(b"a" * (MAX_INPUT_BYTES + 1))


def test_byte_order_mark_counts_towards_the_size() -> None:
    """AC-2, REQ-2: the mark is part of the input bytes."""
    assert len(decode_input(BOM + b"a" * (MAX_INPUT_BYTES - 3))) == MAX_INPUT_BYTES - 3
    with pytest.raises(InputError, match="larger than"):
        decode_input(BOM + b"a" * (MAX_INPUT_BYTES - 2))


@pytest.mark.parametrize(
    ("data", "offset"),
    [
        pytest.param(b"feat: \xff", 6, id="invalid-byte"),
        pytest.param(BOM + b"feat: \xff", 9, id="after-byte-order-mark"),
        pytest.param(BOM + b"\xff", 3, id="first-byte-after-the-mark"),
        pytest.param(b"feat: \xe2\x82", 6, id="incomplete-sequence"),
        pytest.param("ü".encode() + b"\xff", 2, id="bytes-not-characters"),
        pytest.param("feat: x".encode("utf-16"), 0, id="utf-16-with-mark"),
        pytest.param(b"\xef\xbb", 0, id="incomplete-mark"),
        pytest.param(b"a\xed\xa0\x80", 1, id="encoded-surrogate"),
        pytest.param(b"a\xc0\x80", 1, id="overlong-nul"),
    ],
)
def test_invalid_utf8_names_the_original_byte_offset(data: bytes, offset: int) -> None:
    """AC-2: zero-based offsets in the original bytes, including a leading mark."""
    with pytest.raises(InputError) as caught:
        decode_input(data)
    assert str(caught.value) == f"input is not valid UTF-8 (invalid sequence at byte {offset})"


def test_only_one_leading_byte_order_mark_is_removed() -> None:
    """AC-2: with and without one mark the text is the same; other marks stay."""
    assert decode_input(BOM + b"feat: x") == decode_input(b"feat: x") == "feat: x"
    assert decode_input(BOM + BOM + b"feat: x") == "\ufefffeat: x"
    assert decode_input(b"feat: " + BOM + b"x") == "feat: \ufeffx"
    assert decode_input(b"") == decode_input(BOM) == ""


@pytest.mark.parametrize("text", ["a\0b\0", "a\0b", "\0a\0\0b\0", "a\0 \t\r\n\0b\0\n"])
def test_nul_separates_or_terminates(text: str) -> None:
    """AC-3: blank messages are skipped."""
    assert split_messages(text, "nul") == ["a", "b"]


def test_message_text_is_kept_unchanged() -> None:
    """AC-3: a body, footers and CRLF stay inside one message."""
    message = "feat: a\r\n\r\nbody\r\n\r\nRefs: #1\r\n"
    assert split_messages(message, "nul") == [message]
    assert split_messages(message + "\0" + message + "\0", "nul") == [message, message]


@pytest.mark.parametrize(
    "text", ["feat: a\r\n\r\nfix: b\n", "feat: a\rfix: b", "\n \nfeat: a\n\t\nfix: b"]
)
def test_lines_format(text: str) -> None:
    """AC-3: one header per line, for every line ending; blank lines are skipped."""
    assert split_messages(text, "lines") == ["feat: a", "fix: b"]


def test_lines_format_splits_only_at_line_breaks() -> None:
    """REQ-3: other separators known to str.splitlines are left to the parser."""
    assert split_messages("feat: a\u2028b\u0085c\x0bd", "lines") == ["feat: a\u2028b\u0085c\x0bd"]


def test_lines_format_refuses_nul() -> None:
    """AC-3: a NUL means that the wrong format was chosen."""
    with pytest.raises(InputError, match="NUL"):
        split_messages("feat: a\0", "lines")


@pytest.mark.parametrize("text", ["", " ", "\n\t\r\n", "\0\0", " \0\n"])
def test_blank_input_has_no_messages(text: str) -> None:
    """Edge case: empty input and only blank messages."""
    assert split_messages(text, "nul") == []


def test_no_break_space_is_not_a_blank_message() -> None:
    """REQ-3: blank means only spaces, tabs and line breaks."""
    assert split_messages("\u00a0\0a", "nul") == ["\u00a0", "a"]


@pytest.mark.parametrize(("input_format", "separator"), [("nul", "\0"), ("lines", "\n")])
def test_message_limit(input_format: str, separator: str) -> None:
    """AC-2: 100 000 messages are accepted, one more is refused; blanks do not count."""
    text = ("a" + separator + separator) * MAX_MESSAGES
    assert len(split_messages(text, input_format)) == MAX_MESSAGES  # type: ignore[arg-type]
    with pytest.raises(InputError, match="more than 100000 messages"):
        split_messages(text + "a", input_format)  # type: ignore[arg-type]
