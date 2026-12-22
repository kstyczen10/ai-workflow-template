# Spec 001 review: qa-engineer

Recorded on 2026-12-22 in the main Claude Code session (Claude Code 2.1.353, Windows).
The `qa-engineer` subagent was invoked explicitly with the Agent tool on a fresh review packet
built by `.claude/review/build_packet.py --base main` with `--approve` for
`.github/workflows/ci.yml`, `AGENTS.md` and `pyproject.toml` (decision: complete).
This is the report of the final round (round 4): a targeted review of the changes made
after round 3, on the complete packet. Findings of earlier rounds (critical/high/medium/low/info):
round 1: 0/1/4/4/1; round 2: 0/0/1/3/1; round 3: 0/0/1/3/0. Their fixes are summarised in
[M7-spec001-progress.md](../M7-spec001-progress.md), with the fixes made after this round.

The report below is from the subagent's final message.
It was checked with `validate(report, packet)` and passed through `sanitize()` from
`tests/framework/agent_report.py`; it replaced part of two
proposed test strings in F-2 with `<local-path>` (a false positive: `E:` and an escaped tab look like
a Windows path). The manifest's merge base
is abbreviated to 12 characters, because `sanitize()` treats 40 hex characters as a token.

- Packet manifest: {"coverage": "complete", "excluded": [], "merge_base": "7cd1b00aab4e", "changes": [".github/workflows/ci.yml", "AGENTS.md", "docs/adr/0013-releasenote-version-and-parsing-policy.md", "docs/architecture.md", "docs/quality-gates.md", "docs/reports/LATEST.md", "docs/reports/M6-subagents.md", "docs/reports/M7-reviews/001-code-reviewer.md", "docs/reports/M7-reviews/001-qa-engineer.md", "docs/reports/M7-reviews/001-security-reviewer.md", "docs/reports/M7-spec001-progress.md", "docs/roadmap.md", "pyproject.toml", "scripts/check_coverage.py", "specs/001-commits-semver/plan.md", "specs/001-commits-semver/spec.md", "specs/001-commits-semver/tasks.md", "src/releasenote/commits.py", "src/releasenote/version.py", "tests/framework/test_agents.py", "tests/framework/test_check_coverage.py", "tests/test_commits.py", "tests/test_purity.py", "tests/test_version.py"]}

## Review: qa-engineer

- Packet: build/review/packet
- Coverage: complete
- Not reviewed: none
- Verdict: no-blocking-findings
- Findings: 0 critical, 0 high, 1 medium, 2 low, 1 info

Method: I read all 24 included files in `files/` in full, plus the diff hunks of the tracked files. The untracked files were read as their full copies. I did not run any tests; statements about surviving mutants come from reading the code.

Round-3 follow-ups checked:
- Round-3 F-1 (manifest checks) is resolved: tests/framework/test_agents.py:336-337 asserts the 12-character merge base and both source paths.
- Round-3 F-3 (component limit) is resolved: tests/test_version.py:278-279 and 290-293 test MAX_COMPONENT + 1 and MAX_COMPONENT itself, on directly built versions.
- Round-3 F-4 (loose level check) is resolved: tests/test_commits.py:437-450 asserts the exact level per case.
- Round-3 F-2 (plan test names) is resolved for the names it listed; the tests added since then leave one new omission (F-4 below).
- `percent_covered` range: values above 100, below 0, too large for a float, boolean and non-finite are each rejected with an asserted reason.

Clauses of the amended REQ-3 and AC-5, with tests in tests/test_commits.py:

| Clause | Test evidence | Result |
|---|---|---|
| Malformed line after a blank line raises | :174, :175, :177 | covered |
| Malformed line directly after a footer line raises | :176, :179 | covered |
| Malformed line after continuation text in the footer section raises | :180 | covered |
| Malformed line directly after body text stays in the body | :197-201 | covered |
| Empty value raises, also with blank continuation lines and in a second footer | :171-173, :532-535 | covered |
| `BREAKING CHANGE: ` plus a non-blank continuation line is breaking | :146 | covered |
| `!`, both tokens, both together, first of two footers | :140-145 | covered |
| Other malformed tokens are body or continuation text | :125-131 | covered |
| Other spellings "are ordinary footers" | :157-165 | only non-breaking is asserted (F-1) |
| Colon "without the following space" | end of line and a letter only | tab not tested (F-2) |

### F-1: "Other spellings are ordinary footers" is not tested, and is not true for the lower-case spelling with a space

- Severity: medium
- Category: tests
- Location: specs/001-commits-semver/spec.md:62, docs/adr/0013-releasenote-version-and-parsing-policy.md:53, tests/test_commits.py:157-165, src/releasenote/commits.py:28
- Evidence: REQ-3 says "Other spellings, such as lower case or the ` #` separator, are ordinary footers." `test_other_spellings_are_not_breaking` asserts only `breaking is False` and `breaking_description is None`, never `footers` or `body`. A change that dropped these footers or moved them to the body would pass. The gap hides a mismatch: `breaking change: y` contains a space and is not the exact text `BREAKING CHANGE`, so `_FOOTER` does not match it and it becomes body text with no footers. That agrees with REQ-2 but contradicts the REQ-3 sentence and ADR-0013 item 6. The other three parameters do become footers. AC-5 itself (not breaking) holds.
- Recommendation: Add expected `body` and `footers` to the test. For `fix: x`, a blank line, then the footer: `Breaking-Change: y` gives `(Footer("Breaking-Change", "y", ": "),)`; `breaking-change: y` gives `(Footer("breaking-change", "y", ": "),)`; `BREAKING CHANGE #y` gives `(Footer("BREAKING CHANGE", "y", " #"),)`, each with body `None`; `breaking change: y` gives body `breaking change: y` and footers `()`. Also add `test_hash_breaking_footer_is_not_the_first_description`: footers `BREAKING CHANGE #a` then `BREAKING CHANGE: b` give breaking description `b`. With human approval, reword REQ-3 and ADR-0013 item 6 so that spellings that are valid REQ-2 tokens are ordinary footers and `breaking change: y` is body or continuation text. No parser change is needed.
- Verification: Verified

### F-2: A tab after the breaking colon is not tested

- Severity: low
- Category: tests
- Location: tests/test_commits.py:168-182, src/releasenote/commits.py:30
- Evidence: REQ-3 rejects a colon "without the following space". The code uses `(?! )`, so `BREAKING CHANGE:` followed by a tab is rejected. The malformed cases use only the end of the line or the letter `y`; the tab at line 173 comes after a space. A mutant `(?!\s)` would pass every test, and would silently read `BREAKING CHANGE:<tab>y` as body or continuation text, which is the missed breaking change this rule prevents.
- Recommendation: Add two cases to `test_empty_or_malformed_breaking_footer`: `"fix: x\n\nBREAKING CHANG<local-path>"` and `"fix: x\n\nRefs: #1\nBREAKING-CHANG<local-path>"`. Expected: `CommitError` containing `malformed BREAKING CHANGE footer`.
- Verification: Verified

### F-3: The lower bound of the new percent_covered range is not tested as accepted

- Severity: low
- Category: tests
- Location: scripts/check_coverage.py:69, tests/framework/test_check_coverage.py:51-61
- Evidence: The new check is `not 0 <= percent <= 100`. The value 100 is accepted in tests, and -1 and 100.5 are rejected, but no test has a valid report with 0% coverage. A mutant `0 < percent` survives and would report a consistent 0% report as malformed (exit 2) instead of below the threshold (exit 1). Neither is a false pass. A valid integer percent, which the code accepts, is also untested.
- Recommendation: Add `((0, 100), (0, 100), 1)` to `test_thresholds_are_separate`. Add `test_integer_percent_is_accepted`: `report((100, 100), (100, 100))` with `percent_covered` set to the integer `100` gives exit 0.
- Verification: Verified

### F-4: Small traceability leftovers from this round

- Severity: info
- Category: documentation
- Location: specs/001-commits-semver/plan.md:154, specs/001-commits-semver/plan.md:87, tests/framework/test_check_coverage.py:70-71
- Evidence: The AC-5 row does not name `test_malformed_breaking_line_directly_after_body_text_is_body_text`, the only test for the last AC-5 sentence, and its cases do not mention malformed lines inside the footer section. Plan line 87 lists only the percent mismatch, not the new 0 to 100 range. The docstring of `test_combined_figure_alone_does_not_pass` says "92% combined", but its data and its own comment give 96%.
- Recommendation: Add the test name and the footer-section cases to the AC-5 row, add "or is not a number from 0 to 100" to plan line 87, and change 92% to 96% in the docstring.
- Verification: Verified
