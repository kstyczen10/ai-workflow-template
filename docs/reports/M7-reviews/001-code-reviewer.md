# Spec 001 review: code-reviewer

Recorded on 2026-12-22 in the main Claude Code session (Claude Code 2.1.353, Windows).
The `code-reviewer` subagent was invoked explicitly with the Agent tool on a fresh review packet
built by `.claude/review/build_packet.py --base main` with `--approve` for
`.github/workflows/ci.yml`, `AGENTS.md` and `pyproject.toml` (decision: complete).
This is the report of the final round (round 4): a targeted review of the changes made
after round 3, on the complete packet. Findings of earlier rounds (critical/high/medium/low/info):
round 1: 0/0/1/4/3; round 2: 0/0/0/3/1; round 3: 0/0/1/2/0. Their fixes are summarised in
[M7-spec001-progress.md](../M7-spec001-progress.md), with the fixes made after this round.

The report below is from the subagent's final message. The short introduction
before the report heading is omitted.
It was checked with `validate(report, packet)` and passed through `sanitize()` from
`tests/framework/agent_report.py`; nothing needed redaction. The manifest's merge base
is abbreviated to 12 characters, because `sanitize()` treats 40 hex characters as a token.

- Packet manifest: {"coverage": "complete", "excluded": [], "merge_base": "7cd1b00aab4e", "changes": [".github/workflows/ci.yml", "AGENTS.md", "docs/adr/0013-releasenote-version-and-parsing-policy.md", "docs/architecture.md", "docs/quality-gates.md", "docs/reports/LATEST.md", "docs/reports/M6-subagents.md", "docs/reports/M7-reviews/001-code-reviewer.md", "docs/reports/M7-reviews/001-qa-engineer.md", "docs/reports/M7-reviews/001-security-reviewer.md", "docs/reports/M7-spec001-progress.md", "docs/roadmap.md", "pyproject.toml", "scripts/check_coverage.py", "specs/001-commits-semver/plan.md", "specs/001-commits-semver/spec.md", "specs/001-commits-semver/tasks.md", "src/releasenote/commits.py", "src/releasenote/version.py", "tests/framework/test_agents.py", "tests/framework/test_check_coverage.py", "tests/test_commits.py", "tests/test_purity.py", "tests/test_version.py"]}

## Review: code-reviewer

- Packet: build/review/packet/
- Coverage: complete
- Not reviewed: none
- Verdict: no-blocking-findings
- Findings: 0 critical, 0 high, 0 medium, 5 low, 2 info

### F-1: ADR-0013 still says a malformed breaking footer is never read as body text

- Severity: low
- Category: documentation
- Location: docs/adr/0013-releasenote-version-and-parsing-policy.md:55-57, docs/adr/0013-releasenote-version-and-parsing-policy.md:107-108
- Evidence: Item 6 says such a token is rejected "so that a malformed breaking footer is never silently read as body text", with no condition. The amended REQ-3, the code and `test_malformed_breaking_line_directly_after_body_text_is_body_text` keep it as body text directly after body text. The consequence "so nothing is lost silently" also conflicts with the known limit in item 6, where near-miss spellings are read as text without any report.
- Recommendation: Use the REQ-3 condition in item 6 (rejected after a blank line or inside the footer section; body text directly after body text). Limit the consequence to rejected messages and refer to the known limit. No code change.
- Verification: Verified

### F-2: REQ-7 says NONE always returns None, but an out-of-range Version raises

- Severity: low
- Category: documentation
- Location: specs/001-commits-semver/spec.md:90-91, src/releasenote/version.py:88-92
- Evidence: The spec says "`NONE` always returns `None`". The code checks the components before the `NONE` return, and `test_directly_built_out_of_range_version_is_refused` expects `VersionError` for every level, including `NONE`. After round 3 the ADR, plan and T-11 were qualified, but the spec was not. REQ-13 does not mention the check on directly built versions either.
- Recommendation: With the human's approval, change REQ-7 to "for any valid version" and state in REQ-13 that `next_version` refuses components that are not integers from 0 to `MAX_COMPONENT`.
- Verification: Verified

### F-3: Status documents list decisions as open that are already made

- Severity: low
- Category: documentation
- Location: docs/reports/M7-spec001-progress.md:203-206, docs/reports/LATEST.md:29-30
- Evidence: Both files still ask the human to decide on near-miss detection and on the REQ-3 wording. The same progress report records both as decided (lines 87-88 and 163-165), as do the spec approval section and the tasks log. This goes beyond the announced stale items (fourth review, 999 tests).
- Recommendation: In the planned update, remove these two items from both lists as well as the fourth-review item.
- Verification: Verified

### F-4: tasks.md is still Approved although T-18 is checked

- Severity: low
- Category: process
- Location: specs/001-commits-semver/tasks.md:3, specs/001-commits-semver/tasks.md:29
- Evidence: T-18 says to "set `tasks.md` to `Done` when every task is checked". All 18 tasks are checked, but the status is still `Approved`. So T-18 is marked complete with one of its steps not done.
- Recommendation: Set the status to `Done` once this round is recorded, or uncheck T-18 until then.
- Verification: Verified

### F-5: The plan leaves out the new AC-5 test and two checker rules

- Severity: low
- Category: documentation
- Location: specs/001-commits-semver/plan.md:154, specs/001-commits-semver/plan.md:80-87
- Evidence: The AC-5 row does not name `test_malformed_breaking_line_directly_after_body_text_is_body_text`, the only test for the last AC-5 sentence. The list of invalid coverage data omits counts above `MAX_COUNT` and a `percent_covered` that is not a number from 0 to 100, both of which the script rejects with exit code 2.
- Recommendation: Add the test name to the AC-5 row and the two rules to the list.
- Verification: Verified

### F-6: A paragraph in quality-gates.md now runs into the list above it

- Severity: info
- Category: documentation
- Location: docs/quality-gates.md:72-73
- Evidence: The change removed the blank line before "The gate is only as meaningful as the tests behind it", so Markdown renders that paragraph as part of the `scripts/check_coverage.py` bullet. "The gate" is also unclear now that there are two gates.
- Recommendation: Add a blank line before line 73 and write "These gates are only as meaningful as the tests behind them".
- Verification: Verified

### F-7: A coverage test docstring gives the wrong combined figure

- Severity: info
- Category: documentation
- Location: tests/framework/test_check_coverage.py:70-71
- Evidence: The docstring says "92% combined with 80% branch coverage". The data is 120 of 125, which is 96%, as the comment on the next line says.
- Recommendation: Change 92% to 96% in the docstring.
- Verification: Verified
