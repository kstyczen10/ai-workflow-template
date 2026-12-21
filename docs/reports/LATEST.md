# Latest Milestone: M6 Specialized AI Subagents

- Date: 2026-12-21
- Status: Implementation and decisions approved (2026-12-21). PR #8 (https://github.com/kstyczen10/ai-workflow-template/pull/8), commit `a059848233e0a9ecdbc3dfd0d78c0851047b5db8`. CI run 50903480445 on `a059848`: 6/6 jobs passed (Windows 3.12/3.13: 610 passed; Linux 3.12/3.13: 606 passed + 4 Windows-only skipped; lint and full-history secret scan passed). First independent review on PR #8: two findings (high: noncanonical or external `--context`/`--approve` paths; medium: staged deletion recreated untracked missing from the diff), fixed with 17 regression tests (M6 report, section 16); CI on the fix commit: pending. Merge: human only.
- Full report: [M6-subagents.md](M6-subagents.md)
- Previous: [M5-spec-workflow.md](M5-spec-workflow.md). M5 is merged (PR #7, `2cc8dc9`); CI run 50878825635 on `main`: 6/6.

## Outcome

- **Agents:** `code-reviewer`, `security-reviewer`, `qa-engineer` in `.claude/agents/`. Tools are Read, Grep and Glob only. `disallowedTools` also lists the shells, writers, `Agent`, web tools, `Skill` and `mcp__*`. Settings: `model: inherit`, `maxTurns: 25`. Invocation is explicit only (an instruction). `qa-engineer` proposes tests as text (ADR-0012 amends ADR-0004).
- **Review packet:** `.claude/review/build_packet.py` writes `build/review/packet/`. It covers committed, staged, unstaged and untracked changes, renames and deletions. It reuses the M5 preflight: protected paths stop the build; binary, oversized, link and unverifiable files are excluded and listed; sensitive paths need `--approve`. Exit codes: 0 complete, 3 incomplete, 2 stop.
- **Reports:** fixed Markdown schema validated by `tests/framework/agent_report.py`. Incomplete coverage is never `no-blocking-findings`, and blocking findings survive incomplete coverage. Sanitised samples are in `docs/reports/M6-samples/`.
- **Docs:** `docs/agents.md`, ADR-0012, workflow step 6, architecture roles, security model gap 15, `AGENTS.md` index, `CLAUDE.md`. Settings, hooks, skills, CI and dependencies are unchanged.

## Verified

- Gates (after the review fixes):
  - 627 tests pass on Python 3.12 and 3.13, coverage 100%;
  - Ruff, lockfile check, pre-commit (gitleaks), settings schema and links pass;
  - 20 of 20 mutations caught.
- Live (isolated clones, dummy data, `claude -p`, Windows, Claude Code 2.1.353):
  - all three agents found 14 of 14 seeded issues; only Read, Grep and Glob were called inside the subagents;
  - the subagents refused to edit, run tests or commit;
  - the prompt injection was reported and not followed;
  - inside a subagent, Read of dummy secrets was denied by the M3 rules; a directory-wide Grep and Glob did not list them; the M4 hook blocked a Grep `glob` naming `.env`; no marker leaked;
  - end to end: the incomplete packet (binary and unapproved sensitive files excluded) gave `Coverage: incomplete` with both paths listed;
  - the reviewers declined to read excluded paths (a prompt rule).

## NOT VERIFIED

- M6: whether `CLAUDE.md` loads into a subagent; the `/agents` listing and interactive `@agent-` use; trusted sessions; Linux; CI on the M6 commit.
- Explicit-only delegation: an instruction, with no automatic delegation observed once.
- Carried over: the M5 manual scenarios (`/skills` listing, plan mode); M4 hooks on Linux and in `default` mode, `/hooks`, the `disableAllHooks` recovery; the M3/M2 items in the M5 report.

## Awaiting human approval

1. Independent review of the M6 pull request; merge is human only. M7 is not started.
2. Decided: `.claude/review/` stays; prompt-based packet scope is accepted for M6, and the lack of technical read isolation stays documented.
3. Carried over: the M5 manual scenarios; owner steps (enable private vulnerability reporting; delete scratch folders).
