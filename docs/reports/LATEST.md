# Latest Milestone: M2 Agent Instructions

- Date: 2026-12-20
- Status: Implemented and validated locally; manual check pending; not committed
- Branch: `feat/agent-instructions` (base `main` at `1969d61`)
- Full report: [M2-agent-instructions.md](M2-agent-instructions.md)
- Previous: [M1-continuous-integration.md](M1-continuous-integration.md) (merged in PR #2)

## Outcome

`AGENTS.md` (shared rules, resume procedure, document index, commands, conventions,
testing, security, Git, approvals, reporting), `CLAUDE.md` (`@AGENTS.md` import plus
Claude Code specifics), `docs/context-engineering.md`, ADR-0008, and
`tests/test_agent_instructions.py`. 140 of 200 lines.

## Verified

- Import and loading behaviour against the official Claude Code memory documentation.
- `uv lock --check`, Ruff, pytest (9 passed on 3.12 and 3.13), pre-commit: pass.
- Instruction tests fail on broken links, extra imports, changed import line, line budget.
- CI on `main` after PR #2: run 50677620140 success.
- Branch protection: enabled; required reviews now 0; **no required status checks**.

## Not verified

- Fresh-session context discovery (manual; procedure in `docs/context-engineering.md`).
- CI on this branch (not pushed). Other agents' handling of `AGENTS.md`.

## Awaiting human approval

1. Manual context check; then commit, push and open the M2 pull request.
2. Required status checks on `main`; Dependabot PR #3.
3. Merge; then M3.
