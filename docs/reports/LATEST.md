# Latest Milestone: M3 Agent Permissions

- Date: 2026-12-20
- Status: Pull request open; GitHub Actions results pending (see the pull request checks); not merged
- Branch: `feat/agent-permissions` (base `main` at `7dc2870`)
- Full report: [M3-permissions.md](M3-permissions.md)
- Previous: [M2-agent-instructions.md](M2-agent-instructions.md) (merged in PR #4)

## Outcome

`.claude/settings.json` (Bash and PowerShell; allow: exact project commands and
read-only Git; ask: commit, push, PR changes, dependency changes, WebFetch, edits to
security files; deny: `gh pr merge`, destructive Git, `curl`/`wget`, secret reads;
bypass mode disabled), `docs/security-model.md` (9 documented gaps), `SECURITY.md`,
ADR-0009, `tests/test_claude_settings.py`, human-only merge rule in `AGENTS.md`.

## Verified

- Docs: permission syntax and semantics (official permissions and settings pages).
- 47 tests pass on Python 3.12 and 3.13; Ruff; pre-commit; links. 7 of 7 config mutations caught.
- Live deny in the agent session: `.env` read (Read tool and `cat`), `curl`, `rm -rf`.
- Live gap: a `.env` outside the project directory is not protected.
- Manual, owner, isolated repo, `default` mode (Claude Code 2.1.353): `.env` read denied;
  `git commit --dry-run` prompted and was refused (not executed); `git status --short` and
  pytest (7 passed) ran without prompts.
- Branch protection on `main`: six required CI checks, 0 approvals, admins enforced.
- Schema: `.claude/settings.json` valid against SchemaStore (check-jsonschema 0.40.0, exit code 0).

## Not verified

- `/permissions` listing and `gh pr merge` denial in a `default`-mode session (not tested).
- Corrected fresh-session context check (carried over from M2).

## Awaiting human approval

1. Review and merge of the M3 pull request (human only).
2. Enable private vulnerability reporting on GitHub; delete the scratch test repository.
3. Optional: remaining scenarios and corrected context check. Then M4.
