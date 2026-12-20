# Latest Milestone: M4 Hooks

- Date: 2026-12-20
- Status: PR #6 open; CI run 50691153889 on `42a375d`: 6/6 jobs passed (Linux 311 passed + 2 Windows-only junction tests skipped; Windows 313 passed; Python 3.12 and 3.13); awaiting independent review; not merged
- Branch: `feat/hooks` (base `main` at `7dccf90`)
- Full report: [M4-hooks.md](M4-hooks.md)
- Previous: [M3-permissions.md](M3-permissions.md). M3 is merged (PR #5); CI on `0b04e14` passed (run 50685308006, 6/6); CI on `main` at `7dccf90` passed.

## Outcome

- **Hooks:** three, in `.claude/hooks/`, registered in `.claude/settings.json` in exec form (`uv run --offline --no-sync --no-python-downloads --project ${CLAUDE_PROJECT_DIR} python -I <hook>`):
  - `guard_shell.py` (Bash/PowerShell, fail-closed);
  - `protect_paths.py` (file tools, fail-closed);
  - `format_python.py` (fail-open `ruff format`).
- **Policy:** hooks never return `allow`, and the M3 `permissions` block is unchanged (hash test).
- **Docs:** ADR-0010; `docs/security-model.md` updated. Hooks are not a sandbox.

## Verified

- Docs: hook registration, input, exit codes and the effect of `onFailure` (official hooks pages).
- Live probes on Windows:
  - exec form, `${CLAUDE_PROJECT_DIR}` in `args`, arguments with spaces;
  - fail-closed for a crash, timeout, missing script or missing executable;
  - a crash without `onFailure` lets the call through.
- Live in an isolated repository without a remote, blocked by the hooks (not by M3):
  - `git -C . push -f`, `git push origin x --force`, `rm -fr`;
  - PowerShell force push and `Remove-Item`;
  - `.env` read outside the project, a write under `.git/`.
- Live: the formatter reformatted a demo file.
- Tests:
  - 313 pass on Python 3.12 and 3.13 (264 hook tests, none skipped), plus Ruff, pre-commit, links and the schema (exit 0);
  - all 15 mutations caught (two only after tests were added; one was equivalent).
- Registered invocation: about 0.14 s per call; the test enforces < 2 s (also passed on Linux in CI).

## NOT VERIFIED

- Hooks live on Linux, or in a fresh `default`-mode session; the `/hooks` listing; the `disableAllHooks` recovery.
- M3: the `/permissions` listing; the `gh pr merge --help` and `Remove-Item` rules on their own (hooks now act first).
- M2: the corrected fresh-session context check.

## Awaiting human approval

1. Independent review of PR #6.
2. Merge (human only). Enable private vulnerability reporting; delete scratch repositories.
3. Then M5.
