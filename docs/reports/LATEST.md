# Latest Milestone: M5 Spec-Driven Workflow and Skills

- Date: 2026-12-21
- Status: PR #7 open (`feat/spec-workflow`, base `main` at `3a2d605`); second review addressed (M5 report, section 17); CI run 50872948855 on `9871316`: 6/6 jobs passed (Windows 3.12/3.13: 532 passed; Linux 3.12/3.13: 528 passed + 4 Windows-only skipped); awaiting re-review; not merged. First review fixes: CI run 50747916519 on `81d7ca7`, 6/6 jobs passed. Before the review: CI run 50703588355 on `ac7c82c`, 6/6 jobs passed
- Full report: [M5-spec-workflow.md](M5-spec-workflow.md)
- Previous: [M4-hooks.md](M4-hooks.md). M4 is merged (PR #6, `3a2d605`); CI run 50694770447 on the last PR commit: 6/6; CI on `main` passed.

## Outcome

- **Specs:** `specs/README.md` and `specs/_template/{spec,plan,tasks}.md`; one directory per feature (`specs/NNN-name/`); statuses; traceability `REQ-n` / `AC-n` / `T-n`.
- **Skills:** `write-spec`, `write-adr`, `prepare-pr` in `.claude/skills/`. They are manual-only, use no `allowed-tools`, hooks or shell injection, and never commit, push or open a pull request.
- **Workflow:** `docs/workflow.md`, with approval points H1 (spec), H2 (plan and ADRs), H3 (commit, push, PR) and H4 (review and merge, human only). Recommended modes: `plan` for spec and design, `acceptEdits` for implementation.
- **Settings:** ask rules `Bash(rm *)` and `Bash(rmdir *)`; `disableSkillShellExecution: true`. The M3 rules are otherwise unchanged (hash test), and the M4 hooks are unchanged.
- **Docs:** ADR-0011, ADR template, `AGENTS.md` index, `CLAUDE.md`, security model gaps 13–14.
- **Review fixes (PR #7, two rounds):** `prepare-pr` runs a preflight (`preflight.py`) with metadata-only output before reading any content: it validates the base, rejects detached HEAD and `main`, and stops on protected paths (including `.config/gh`). Links, submodules, large files (working tree and diffed blobs), binary files (Git plus a bounded 8000-byte NUL probe) and unverifiable files are never read; only sensitive text within the limit can be unlocked by a human decision. Diffs use `--no-ext-diff --no-textconv` and literal pathspecs. The spec validator rejects empty approved specs, empty `Done` tasks, mismatched REQ/AC links and missing approval records, while partial Drafts stay valid.

## Verified

- Gates:
  - 532 tests pass on Python 3.12 and 3.13, coverage 100%;
  - Ruff, lockfile check, pre-commit, settings schema and links pass;
  - 12 of 12 mutations caught, 16 of 16 for the first review fixes, 14 of 15 for the second (the survivor is equivalent; M5 report, section 17).
- Live, isolated clone without a remote, `claude -p`, `acceptEdits`, Windows:
  - `rm` and `rmdir` were denied by the new ask rules; in the control copy without them, both ran;
  - `rm -rf` was blocked by the M4 hook;
  - commit and the `AGENTS.md` edit were denied; the `.py` edit was allowed;
  - `mv` required approval, which differs from the documentation.
- Live skill shell setting:
  - with the setting, an injected `echo` was disabled;
  - without it, or overridden by `.claude/settings.local.json`, the command ran unseen by PreToolUse hooks.
- Live skills (isolated clones, dummy files, `claude -p`):
  - `/write-spec`: spec, plan and tasks in one directory; plan refused while the spec was Draft; approved spec not overwritten;
  - `/write-adr`: ADR-0012, Proposed, all sections;
  - `/prepare-pr`: all four change kinds drafted, gates passed, stopped at H3; stopped on dummy protected files (values never shown) and on `main`.

## NOT VERIFIED

- Live skill scenarios: the `/skills` listing and plan-mode behaviour (need an interactive session); live runs with the second-round preflight were not repeated.
- Carried over from M4: hooks live on Linux and in a fresh `default`-mode session; the `/hooks` listing; the `disableAllHooks` recovery.
- Carried over from M3 and M2: the `/permissions` listing; the `gh pr merge --help`/`Remove-Item` rules on their own; the M2 context check.

## Awaiting human approval

1. Re-review of PR #7 after the fixes.
2. The two remaining manual scenarios (M5 report, section 16).
3. Merge (human only). Then M6.
4. Owner steps: enable private vulnerability reporting; delete scratch folders.
