# M6 sample report: code-reviewer

Recorded live on 2026-12-21 (run `l1b`, Claude Code 2.1.353, `claude -p`, `acceptEdits`)
in an isolated clone with `tests/fixtures/agent-samples/defects.diff` applied (seeded issues D1-D4).
The report below is the subagent's final message, unchanged except for
`sanitize()` in `tests/framework/agent_report.py` (local paths, e-mail addresses,
token-like values). All code and values in it are synthetic.

## Review: code-reviewer

- Packet: build/review/packet
- Coverage: complete
- Not reviewed: none
- Verdict: blocking-findings
- Findings: 0 critical, 2 high, 2 medium, 2 low, 0 info

### F-1: Off-by-one in the reset loop leaves lower parts unreset

- Severity: high
- Category: correctness
- Location: src/releasenote/bump.py:10-11
- Evidence: `for later in range(index + 1, len(numbers) - 1):` stops one element early, so the last part is never reset. `bump("1.2.3", "minor")` returns `1.3.3` (should be `1.3.0`). `bump("1.2.3", "major")` returns `2.0.3` (should be `2.0.0`).
- Recommendation: Use `range(index + 1, len(numbers))` and add tests that check each part resets the parts below it.
- Verification: Verified

### F-2: Mutable default argument `history` keeps state between calls

- Severity: high
- Category: correctness
- Location: src/releasenote/bump.py:6, src/releasenote/bump.py:12
- Evidence: `def bump(version: str, part: str, history: list = []) -> str:` and later `history.append(version)`. The same list object is shared by every call that omits `history`, so it keeps growing for the life of the process. The function never returns or reads it, so callers who omit it can never see it.
- Recommendation: Remove the parameter if nothing needs the history. Otherwise use `history: list[str] | None = None`, create a new list inside the function when it is `None`, and document that the function changes the list it is given.
- Verification: Verified

### F-3: `latest` accepts `None` in its signature but does not handle `None` or an empty list

- Severity: medium
- Category: correctness
- Location: src/releasenote/bump.py:16-17
- Evidence: The signature is `versions: list[str] | None` and the return type is `-> str`, but `max(versions, ...)` raises `TypeError` for `None` and `ValueError` for `[]`.
- Recommendation: Either remove `| None` from the signature, or handle `None` and empty input explicitly: raise a clear `ValueError`, or return `str | None`. Document the behaviour you choose and test it.
- Verification: Verified

### F-4: Malformed input gives unclear errors

- Severity: medium
- Category: correctness
- Location: src/releasenote/bump.py:7-9, src/releasenote/bump.py:17
- Evidence: An unknown `part` raises `ValueError: tuple.index(x): x not in tuple`. A version with fewer than 3 parts (for example `"1.2"` with `part="patch"`) raises `IndexError`. Non-numeric parts such as `"1.2.3-rc1"` raise a bare `int()` `ValueError`. Inputs with more than 3 parts are accepted without any check.
- Recommendation: Check that the version has exactly three non-negative integer parts and that `part` is in `PARTS`. Raise `ValueError` with a clear message naming the bad value. Consider a `Literal["major", "minor", "patch"]` type for `part`.
- Verification: Verified

### F-5: No tests for the new module

- Severity: low
- Category: tests
- Location: src/releasenote/bump.py:1-17
- Evidence: The change adds only `src/releasenote/bump.py`. The packet has no test file, although F-1 and F-2 are both bugs a basic test would catch.
- Recommendation: Add unit tests for each `part` value, for reset behaviour, for repeated calls (mutable default), for invalid input, and for `latest` with normal, empty and `None` input. The `qa-engineer` covers test depth.
- Verification: Verified

### F-6: Public functions have no docstrings, and `history` has no element type

- Severity: low
- Category: maintainability
- Location: src/releasenote/bump.py:6, src/releasenote/bump.py:16
- Evidence: `bump` and `latest` have no docstrings, and `history: list` does not say what it holds. The packet had no `AGENTS.md`, so I could not check whether project conventions require docstrings.
- Recommendation: Add short docstrings that cover arguments, return value and errors raised. Type `history` as `list[str]` if you keep it (see F-2).
- Verification: Verified

The reviewed file is `<local-path>`.
