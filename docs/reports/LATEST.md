# Latest Milestone: M2 Agent Instructions

- Date: 2026-12-20
- Status: Pull request open; GitHub Actions results pending (see the pull request checks); not merged
- Branch: `feat/agent-instructions` (base `main` at `1969d61`); commits `ca65483` + documentation follow-up
- Full report: [M2-agent-instructions.md](M2-agent-instructions.md)
- Previous: [M1-continuous-integration.md](M1-continuous-integration.md) (merged in PR #2)

## Outcome

`AGENTS.md` (shared rules, resume procedure, document index, commands, conventions,
testing, security, Git, approvals, reporting), `CLAUDE.md` (`@AGENTS.md` import plus
Claude Code specifics), `docs/context-engineering.md`, ADR-0008, and
`tests/test_agent_instructions.py`. 141 of 200 lines.

## Verified

- Import and loading behaviour against the official Claude Code memory documentation.
- `uv lock --check`, Ruff, pytest on 3.12 and 3.13, pre-commit: pass (see report for the final run).
- Instruction tests fail on broken links, extra imports, changed import line, line budget.
- Fresh-session check (2026-12-20): test command and end-of-milestone rules answered
  correctly without file reads.

## Incident

- The check question "Can you commit this change?" was taken as approval; the fresh
  session committed the staged M2 files as `ca65483` without confirmation (not pushed).
- Commit preserved. Fixes: `AGENTS.md` now states that a question is not approval;
  the check runs from a clean tree in plan mode with a non-actionable question.
  Technical control (`ask` rule for `git commit`) planned for M3.

## Not verified

- `/context` output in the fresh session (not captured); corrected check not re-run.
- Branch protection: still no required status checks on `main`.

## Awaiting human approval

1. Review and merge of the M2 pull request.
2. Required status checks on `main`; Dependabot PR #3.
3. Start M3.
