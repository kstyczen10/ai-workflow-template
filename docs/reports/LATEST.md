# Latest Milestone: M5 Spec-Driven Workflow and Skills

- Date: 2026-12-21
- Status: PR #7 open (`feat/spec-workflow`, base `main` at `3a2d605`); CI run 50703588355 on `ac7c82c`: 6/6 jobs passed (Windows 3.12/3.13: 452 passed; Linux 3.12/3.13: 448 passed + 4 Windows-only skipped); awaiting independent review; not merged
- Full report: [M5-spec-workflow.md](M5-spec-workflow.md)
- Previous: [M4-hooks.md](M4-hooks.md). M4 is merged (PR #6, `3a2d605`); CI run 50694770447 on the last PR commit: 6/6; CI on `main` passed.

## Outcome

- **Specs:** `specs/README.md` and `specs/_template/{spec,plan,tasks}.md`; one directory per feature (`specs/NNN-name/`); statuses; traceability `REQ-n` / `AC-n` / `T-n`.
- **Skills:** `write-spec`, `write-adr`, `prepare-pr` in `.claude/skills/`. They are manual-only, use no `allowed-tools`, hooks or shell injection, and never commit, push or open a pull request.
- **Workflow:** `docs/workflow.md`, with approval points H1 (spec), H2 (plan and ADRs), H3 (commit, push, PR) and H4 (review and merge, human only). Recommended modes: `plan` for spec and design, `acceptEdits` for implementation.
- **Settings:** ask rules `Bash(rm *)` and `Bash(rmdir *)`; `disableSkillShellExecution: true`. The M3 rules are otherwise unchanged (hash test), and the M4 hooks are unchanged.
- **Docs:** ADR-0011, ADR template, `AGENTS.md` index, `CLAUDE.md`, security model gaps 13–14.

## Verified

- Gates:
  - 452 tests pass on Python 3.12 and 3.13, coverage 100%;
  - Ruff, lockfile check, pre-commit, settings schema and links pass;
  - 12 of 12 mutations caught.
- Live, isolated clone without a remote, `claude -p`, `acceptEdits`, Windows:
  - `rm` and `rmdir` were denied by the new ask rules; in the control copy without them, both ran;
  - `rm -rf` was blocked by the M4 hook;
  - commit and the `AGENTS.md` edit were denied; the `.py` edit was allowed;
  - `mv` required approval, which differs from the documentation.
- Live skill shell setting:
  - with the setting, an injected `echo` was disabled;
  - without it, or overridden by `.claude/settings.local.json`, the command ran unseen by PreToolUse hooks.
- Live `/write-spec`: produced a valid `specs/001-demo-version/spec.md` (Draft) and stopped at H1.

## NOT VERIFIED

- Live skill scenarios: `/skills` listing, plan refusal, overwrite refusal, plan-mode behaviour, `/write-adr`, `/prepare-pr` with staged, unstaged and untracked changes, and `/prepare-pr` on `main`. Not run because the usage limit was reached; steps are in the M5 report, section 7.3.
- Carried over from M4: hooks live on Linux and in a fresh `default`-mode session; the `/hooks` listing; the `disableAllHooks` recovery.
- Carried over from M3 and M2: the `/permissions` listing; the `gh pr merge --help`/`Remove-Item` rules on their own; the M2 context check.

## Awaiting human approval

1. Independent review of PR #7.
2. Run the manual skill scenarios (M5 report, section 7.3).
3. Merge (human only). Then M6.
4. Owner steps: enable private vulnerability reporting; delete scratch folders.
