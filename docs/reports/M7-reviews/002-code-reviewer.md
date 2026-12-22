# Spec 002 review: code-reviewer

Recorded on 2026-12-22 in the main Claude Code session (Claude Code 2.1.353, Windows).
The `code-reviewer` subagent was invoked explicitly with the Agent tool on a fresh review packet
built by `.claude/review/build_packet.py --base main` (decision: complete, no `--approve`
needed; Spec 001 code and `docs/agents.md` as context). This is the report of the final
round (round 3). Findings of earlier rounds (critical/high/medium/low/info):
round 1: 0/0/0/5/1; round 2: 0/0/1/1/1. All findings and their fixes, including the fixes made
after this round, are summarised in [M7-demo-application.md](../M7-demo-application.md).

The report below is from the subagent's final message. It was checked with
`validate(report, packet)` and passed through `sanitize()` from
`tests/framework/agent_report.py`; nothing needed redaction. The manifest's merge base
is abbreviated to 12 characters, because `sanitize()` treats 40 hex characters as a token.

- Packet manifest: {"coverage": "complete", "excluded": [], "merge_base": "aab33359c8a4", "changes": ["README.md", "docs/adr/0013-releasenote-version-and-parsing-policy.md", "docs/adr/0014-changelog-rendering-and-cli-policy.md", "docs/architecture.md", "docs/releasenote.md", "docs/reports/LATEST.md", "docs/reports/M7-spec001-progress.md", "docs/roadmap.md", "specs/001-commits-semver/spec.md", "specs/001-commits-semver/tasks.md", "specs/002-changelog-cli/plan.md", "specs/002-changelog-cli/spec.md", "specs/002-changelog-cli/tasks.md", "src/releasenote/__main__.py", "src/releasenote/cli.py", "src/releasenote/messages.py", "src/releasenote/rendering.py", "tests/fixtures/changelog/expected-section.md", "tests/fixtures/changelog/hostile-texts.json", "tests/fixtures/changelog/one-feature.txt", "tests/test_cli.py", "tests/test_messages.py", "tests/test_purity.py", "tests/test_rendering.py"]}

## Review: code-reviewer

- Packet: build/review/packet/
- Coverage: complete
- Not reviewed: none
- Verdict: no-blocking-findings
- Findings: 0 critical, 0 high, 0 medium, 3 low, 1 info

### F-1: A non-blocking terminal can still give a part of the input as all of it

- Severity: low
- Category: correctness
- Location: src/releasenote/cli.py:113-126
- Evidence: The docstring says "a part is never taken for all of the input", but the loop ends after any chunk when the stream is a terminal: `if not chunk or stream.isatty():`. `BufferedReader.read(n)` on a non-blocking descriptor returns the bytes read so far when the next raw read has no data, not only at end of file. If another process left the terminal non-blocking and some text was already typed, that part is accepted as complete input and can give exit code 0 with a wrong section. Pipes and files are handled correctly, and a normal blocking terminal is correct too. The non-blocking tests use streams that are not terminals, and the terminal test uses one complete chunk, so the combination is untested. This was derived from reading the code and the known behaviour of `io.BufferedReader`; it was not run.
- Recommendation: Either state the exception in the docstring and accept it as a limit, or refuse a non-blocking terminal. Add a test for the chosen behaviour (terminal, partial chunk, then no data).
- Verification: Assumed

### F-2: The new reading rules are not in the spec, ADR-0014 or the user documentation

- Severity: low
- Category: documentation
- Location: specs/002-changelog-cli/spec.md:47-48, specs/002-changelog-cli/spec.md:55-62, specs/002-changelog-cli/plan.md:102-104, docs/adr/0014-changelog-rendering-and-cli-policy.md:41-43, docs/releasenote.md:108-114
- Evidence: The code refuses non-blocking input without data (exit code 2) and stops at a terminal's first end of file. The tests cite REQ-1 and REQ-2 for both. REQ-1 only says that stdin is read "until its end", and REQ-2 does not mention either case. The plan mentions the read loop and the non-blocking refusal, but not the terminal rule. ADR-0014 and the user documentation mention neither. This behaviour was added after H1 and H2, so the approved documents do not cover it.
- Recommendation: Add one sentence for each rule to REQ-1 or REQ-2, with an acceptance criterion in AC-2, and add the terminal rule to plan step 2. A short note under "Limits" in docs/releasenote.md would cover the refusal message. Record it under Approval as an amendment, as was done for the other changes.
- Verification: Verified

### F-3: No record that the renderer check was repeated after the last escaping change

- Severity: low
- Category: process
- Location: specs/002-changelog-cli/tasks.md:45-46, specs/002-changelog-cli/plan.md:169-171, specs/002-changelog-cli/spec.md:304-306
- Evidence: P-4 says that the check is repeated if the escaping or the fixture changes afterwards. AC-9 says that `*`, `_` and `~` after bare URLs stay text "in the test suite and in the renderer check of REQ-16". The progress log records a third check after the round 1 fixes and a fourth check that confirmed the `*`, `_`, `~` problem. It records no check of the current rules, in which these three are entities. The packet therefore does not show that this part of AC-9 is met. The check may have been run without being logged.
- Recommendation: Run the check with the current code and all four fixture lists, or log the run if it already took place, with its date and result. Otherwise list it as NOT VERIFIED in the M7 report.
- Verification: Verified

### F-4: Decision P-3 still describes the old backslash escaping inside URLs

- Severity: info
- Category: documentation
- Location: specs/002-changelog-cli/plan.md:165-168
- Evidence: P-3 says that "GitHub links such an address with the backslash". The characters that are common in addresses (`_`, `&`, `~`) are now entities, so the shown escape is `&#95;` or `&amp;`, as REQ-11, ADR-0014 and docs/releasenote.md correctly say. The decision itself (no special handling of URLs) still holds.
- Recommendation: Write "with the escape" instead of "with the backslash", or add a note that the escapes changed after review rounds 1 and 2.
- Verification: Verified
