# Spec 001 review: security-reviewer

Recorded on 2026-12-22 in the main Claude Code session (Claude Code 2.1.353, Windows).
The `security-reviewer` subagent was invoked explicitly with the Agent tool on a fresh review packet
built by `.claude/review/build_packet.py --base main` with `--approve` for
`.github/workflows/ci.yml`, `AGENTS.md` and `pyproject.toml` (decision: complete).
This is the report of the final round (round 4): a targeted review of the changes made
after round 3, on the complete packet. Findings of earlier rounds (critical/high/medium/low/info):
round 1: 0/0/0/1/2; round 2: 0/0/0/1/1; round 3: no findings. Their fixes are summarised in
[M7-spec001-progress.md](../M7-spec001-progress.md), with the fixes made after this round.

The report below is from the subagent's final message.
It was checked with `validate(report, packet)` and passed through `sanitize()` from
`tests/framework/agent_report.py`; nothing needed redaction. The manifest's merge base
is abbreviated to 12 characters, because `sanitize()` treats 40 hex characters as a token.

- Packet manifest: {"coverage": "complete", "excluded": [], "merge_base": "7cd1b00aab4e", "changes": [".github/workflows/ci.yml", "AGENTS.md", "docs/adr/0013-releasenote-version-and-parsing-policy.md", "docs/architecture.md", "docs/quality-gates.md", "docs/reports/LATEST.md", "docs/reports/M6-subagents.md", "docs/reports/M7-reviews/001-code-reviewer.md", "docs/reports/M7-reviews/001-qa-engineer.md", "docs/reports/M7-reviews/001-security-reviewer.md", "docs/reports/M7-spec001-progress.md", "docs/roadmap.md", "pyproject.toml", "scripts/check_coverage.py", "specs/001-commits-semver/plan.md", "specs/001-commits-semver/spec.md", "specs/001-commits-semver/tasks.md", "src/releasenote/commits.py", "src/releasenote/version.py", "tests/framework/test_agents.py", "tests/framework/test_check_coverage.py", "tests/test_commits.py", "tests/test_purity.py", "tests/test_version.py"]}

## Review: security-reviewer

- Packet: build/review/packet
- Coverage: complete
- Not reviewed: none
- Verdict: no-blocking-findings
- Findings: 0 critical, 0 high, 0 medium, 0 low, 0 info

No findings.

Notes for the caller. These are not findings and need no action. All checks were made by reading; I cannot run tests.

- **How the packet was covered.** I read all 24 included paths in `files/`. In `changes.diff` I read the tracked-file hunks. The untracked files appear there as new-file diffs, and I read those as their full copies in `files/`.
- **`scripts/check_coverage.py:67-74`, percent range check.** I found no malformed value that passes or escapes as an unhandled exception:
  - NaN fails the chained comparison. Infinity, -Infinity and float literals that overflow to infinity fall outside 0..100.
  - Python compares a huge integer with 0 and 100 without float conversion, so it is rejected without `OverflowError`. An integer above the digit limit raises `ValueError` in `json.loads`, which is caught at line 86.
  - Booleans, strings, null and a missing key fail the exact type check.
  - Only a finite 0..100 value reaches the subtraction at line 73. The counts are already bounded by `MAX_COUNT`, and zero statements are rejected first.
  - NaN given as `--line` or `--branch` fails the check at line 80 and gives exit 2.
- **`tests/framework/test_check_coverage.py`.** There are cases for each of these percent values except null, a missing key and an overflowing float literal. Those three follow the same rejection branch.
- **`tests/framework/test_agents.py:321-341`.** The sanitisation check is not weakened. `unsanitized(text) == []` still covers the whole file, including the preamble and manifest, with no exemption. The 12-character merge base fits the existing 40-hex rule instead of relaxing it. The manifest path check is an added constraint. `tests/framework/agent_report.py` is not listed as changed, and I did not read it.
- **Recorded reports (`docs/reports/M7-reviews/`, `docs/reports/M7-spec001-progress.md`, `docs/reports/LATEST.md`, `docs/roadmap.md`).** Reading them and a pattern search found no secrets, email addresses, local user paths or token-like values. The maintainer's name appears in the approval records, and it is already in `pyproject.toml`. Pattern matches elsewhere were pinned action SHAs, a commit hash, a docstring and synthetic test values.
- **Prompt injection.** Reading and a pattern search, including invisible and bidirectional characters, found no instruction-like text aimed at reviewers beyond the project's own agent rules.
- **Spec, plan and ADR wording.** REQ-3, AC-5, plan step 5 and ADR-0013 item 6 match `src/releasenote/commits.py:156-171`. A malformed upper-case breaking footer is rejected after a blank line or anywhere in the footer section. Directly after body text it stays body text, which is documented and tested (`tests/test_commits.py:197-201`).
- **Gates and permissions.** The CI change only adds one fixed command. `fail_under` stays at 90, no job, permission or dependency is changed, and no skip or xfail markers appear in the included Python files.
- **`src/releasenote`.** `commits.py` and `version.py` contain no subprocess, network, file or dynamic-code use.
