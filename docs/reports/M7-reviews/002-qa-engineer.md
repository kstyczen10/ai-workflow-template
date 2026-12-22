# Spec 002 review: qa-engineer

Recorded on 2026-12-22 in the main Claude Code session (Claude Code 2.1.353, Windows).
The `qa-engineer` subagent was invoked explicitly with the Agent tool on a fresh review packet
built by `.claude/review/build_packet.py --base main` (decision: complete, no `--approve`
needed; Spec 001 code and `docs/agents.md` as context). This is the report of the final
round (round 3). Findings of earlier rounds (critical/high/medium/low/info):
round 1: 0/0/4/6/1; round 2: 0/0/0/5/2. All findings and their fixes, including the fixes made
after this round, are summarised in [M7-demo-application.md](../M7-demo-application.md).

The report below is from the subagent's final message. It was checked with
`validate(report, packet)` and passed through `sanitize()` from
`tests/framework/agent_report.py`; nothing needed redaction. The manifest's merge base
is abbreviated to 12 characters, because `sanitize()` treats 40 hex characters as a token.

- Packet manifest: {"coverage": "complete", "excluded": [], "merge_base": "aab33359c8a4", "changes": ["README.md", "docs/adr/0013-releasenote-version-and-parsing-policy.md", "docs/adr/0014-changelog-rendering-and-cli-policy.md", "docs/architecture.md", "docs/releasenote.md", "docs/reports/LATEST.md", "docs/reports/M7-spec001-progress.md", "docs/roadmap.md", "specs/001-commits-semver/spec.md", "specs/001-commits-semver/tasks.md", "specs/002-changelog-cli/plan.md", "specs/002-changelog-cli/spec.md", "specs/002-changelog-cli/tasks.md", "src/releasenote/__main__.py", "src/releasenote/cli.py", "src/releasenote/messages.py", "src/releasenote/rendering.py", "tests/fixtures/changelog/expected-section.md", "tests/fixtures/changelog/hostile-texts.json", "tests/fixtures/changelog/one-feature.txt", "tests/test_cli.py", "tests/test_messages.py", "tests/test_purity.py", "tests/test_rendering.py"]}

## Review: qa-engineer

- Packet: build/review/packet/
- Coverage: complete
- Not reviewed: none
- Verdict: no-blocking-findings
- Findings: 0 critical, 0 high, 0 medium, 3 low, 3 info

### F-1: No record that the renderer check was repeated after `*`, `_` and `~` became entities

- Severity: low
- Category: process
- Location: specs/002-changelog-cli/tasks.md:46, specs/002-changelog-cli/plan.md:169-171, specs/002-changelog-cli/spec.md:304-306
- Evidence: AC-9 requires that `*`, `_` and `~` at the end of bare URLs stay text "in the test suite and in the renderer check of REQ-16". P-4 requires a repeated check after any change to the escaping or the fixture. The last logged check is the fourth one, which confirmed the problem before the fix. No later check of the entity version is recorded in the packet. The unit tests pin the escaped source text; they cannot show what GitHub does with it. The check may have been run and be waiting for the M7 report.
- Recommendation: Before AC-9 and AC-16 are ticked, record a check of the current output for all four fixture keys (`texts`, `automatic`, `after_url`, `between_urls`), with date and result. If it was not run, run it with the synthetic fixture only, or list it as NOT VERIFIED. No new pytest test is needed.
- Verification: Verified

### F-2: A read error after a first successful part has no test

- Severity: low
- Category: tests
- Location: tests/test_cli.py:320-326, src/releasenote/cli.py:113-126
- Evidence: `test_read_error` raises `OSError` on the first `read` only. An implementation that catches an `OSError` inside the loop and returns the data read so far, whenever some data exists, would pass every test. It would give a changelog from truncated input with exit code 0. The current code is correct. The similar "no data yet" case (None after a part) is tested at line 268.
- Recommendation: Parametrise `test_read_error` with a second case, for example `test_read_error[after-a-part]`. Input: `Scripted(b"feat: a\0", OSError(5, "Input/output error"))`. Expected: exit code 2, empty stdout and stderr exactly `releasenote: error: cannot read name: Input/output error\n`.
- Verification: Verified

### F-3: The dynamic-code check can still be passed by simple indirect forms

- Severity: low
- Category: tests
- Location: tests/test_purity.py:85-105, src/releasenote/cli.py:144
- Evidence: The check was strengthened since round 2 and catches direct use. Three forms still pass. `from sys import modules` leaves the import set unchanged and is not a `sys.` attribute. `getattr(sys, "modules")` passes because `getattr` is not restricted. `writer = open; writer(name, "w")` passes because only calls whose function text contains "open" are inspected. The docstring says that the check is "against mistakes, not a sandbox", so this is a residual gap and not a false claim.
- Recommendation: Add three assertions to `test_command_line_has_no_dynamic_code`. (1) No `ast.ImportFrom` node has module `sys`. (2) Every `ast.Name` with id `open` is the `func` of a call. (3) The only `getattr` call in `cli.py` is `getattr(exc, 'strerror', None)`. Expected: the current code passes and each of the three forms fails.
- Verification: Verified

### F-4: Two error tests assert less than their neighbours

- Severity: info
- Category: tests
- Location: tests/test_cli.py:186-188, tests/test_cli.py:797-803
- Evidence: `test_impossible_file_name` asserts only exit code 2, so any other usage error would satisfy it. `test_full_disk` asserts exit code 2 and one line on stderr, but not which line. The in-process and dead-pipe tests do check the message.
- Recommendation: In `test_impossible_file_name`, also expect empty stdout and one stderr line that starts with `releasenote: error: cannot read a\x00b: ` (the NUL shown as an escape). In `test_full_disk`, expect stderr to match `releasenote: error: cannot write stdout: [ -~]+\n` in full.
- Verification: Verified

### F-5: Six Linux-only test cases have not run

- Severity: info
- Category: tests
- Location: tests/test_cli.py:797-803, tests/test_cli.py:810-834
- Evidence: Two `/dev/full` cases and four closed-descriptor cases are skipped on Windows. They are the only real-process evidence for a full disk and for a process that starts without stdout, stdin or stderr (AC-4). In-process tests cover the same branches with stand-in streams, but exit code 120 appears only when a real process shuts down. From reading them, the tests are deterministic and assert the outcome; the closed-descriptor cases match both streams in full.
- Recommendation: Keep these AC-4 parts as NOT VERIFIED in the M7 report until a Linux CI run shows the six cases as passed. Check the skipped count of the Linux job, not only that the job is green.
- Verification: Verified

### F-6: Closure of the round 2 findings and coverage of the acceptance criteria

- Severity: info
- Category: tests
- Location: tests/test_cli.py:303-334, tests/test_cli.py:588-616, tests/test_cli.py:692-708, tests/test_cli.py:791-794, tests/test_rendering.py:143-163, tests/test_purity.py:85-105
- Evidence: This is based on reading only; I ran no test or mutant. Read loop at the limit: closed, because the exact requested sizes are asserted and `<` instead of `<=` fails. Read errors: closed for the first read, see F-2. Quadratic replacement: closed for `str.translate` by an AST guard and a 10 MiB input of `<`; another quadratic method would only be slow, which fits the "no timing assertions" rule of AC-13. Dynamic code: closed for direct use, see F-3. Both outputs failing: closed with real processes. A write returning None or 0: closed, and a retry without progress fails. Excessive escaping at the start: closed. Clock: closed, because a local-time call fails the zone assertion and a positive control shows that the failing clock is effective. Entities for `*`, `_` and `~`: a return to backslashes fails the exact cases, the golden file and `test_escapes_that_a_url_can_break_are_entities`. AC-1 to AC-13 and every listed edge case have a test, subject to F-1 and F-5. AC-14 is a gate result that the packet reports but I could not check. I found no vacuous or nondeterministic test, and the diff of `tests/test_purity.py` weakens no existing check.
- Recommendation: No change needed beyond F-1 to F-5.
- Verification: Verified
