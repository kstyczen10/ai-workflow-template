# ADR-0009: Claude Code permission policy

- Status: Accepted (refines ADR-0005)
- Date: 2026-12-20

## Context

ADR-0005 set the direction: committed permission rules, guard hooks later, and
human approval gates. M3 implements the rules. The official documentation
(permissions and settings pages, read 2026-12-20; Claude Code 2.1.353) states:
rules are evaluated deny, then ask, then allow; rules from all levels are
combined and a deny cannot be overridden; `PowerShell(...)` rules exist; shell
rules match command text and are not a security boundary; the OS sandbox is
not available on native Windows. During M2, a fresh session committed without
confirmation because no technical control required a prompt.

## Decision

- Commit `.claude/settings.json` with `allow`, `ask` and `deny` lists and
  `disableBypassPermissionsMode: "disable"`. Do not set `defaultMode`.
- **allow**: only exact project commands (uv sync/lock check, pytest, Ruff,
  pre-commit) and read-only Git commands, for both Bash and PowerShell.
- **ask**: commits, pushes, merges and rebases, tags, pull request creation and
  changes, `gh api`, dependency changes, web fetching, and edits to security-
  related files (`.claude/`, `.github/`, pre-commit config, `.gitignore`,
  `pyproject.toml`, `uv.lock`, `AGENTS.md`, `CLAUDE.md`, `SECURITY.md`,
  `docs/security-model.md`).
- **deny**: `gh pr merge`, force and mirror pushes, branch deletion pushes, hard
  reset, `git clean`, `git filter-branch`, forced branch deletion, `git config`,
  `rm -rf`, `Remove-Item` (every PowerShell deletion), `sudo`, `curl`, `wget`,
  `Invoke-WebRequest`, `Invoke-RestMethod`,
  and reads of `.env*`, key files, `secrets/`, `~/.ssh`, `~/.aws`, `~/.config/gh`.
- Merging pull requests is human-only (`AGENTS.md`), backed by the deny rule.
- `tests/test_claude_settings.py` enforces structure and required rules.

## Change from ADR-0005

ADR-0005 proposed denying web fetching by default. Fetching official
documentation is required to verify native formats (a project rule), so
`WebFetch` is `ask` instead of `deny`. `curl`, `wget` and the PowerShell web
cmdlets remain denied.

## Alternatives considered

- **Deny all MCP tools (`mcp__*`)**: would also block tools of the host
  application used for planning and reporting; MCP servers are not configured in
  this repository, so there is nothing project-level to deny.
- **Set `defaultMode`**: a project-level mode overrides each user's choice; the
  `ask` and `deny` lists apply in every mode anyway.
- **Argument-level rules for force pushes in every position**: documented as
  fragile; the `git push *` ask rule covers all pushes, and branch protection
  blocks force pushes on `main` server-side.
- **Sandbox settings**: not available on native Windows, the primary platform.
- **`ask` instead of `deny` for `Remove-Item`**: added after the PR #5 review, which
  noted that the PowerShell side had no counterpart to `Bash(rm -rf *)`. Deny is
  broader than the Bash rule (it also blocks single-file deletion), which is
  accepted: deleting files is rare in this workflow and the human can do it.
  `Bash(rm -rf *)` stays an exact-form rule; other `rm` forms are a documented gap.

## Consequences

- Routine checks run without prompts; every outward or irreversible action prompts or is refused.
- Rules can be bypassed by indirect means (see `docs/security-model.md`); hooks
  (M4) and containers are the next layers.
- Agents editing their own configuration are prompted; this includes this repository's maintainers' agents.

*Note (M10, 2026-12-25): the owner approved two more `ask` rules, `Bash(gh release *)` and
`PowerShell(gh release *)` (M10 plan, D-7). No rule named these commands before, although a release is public
and can be hard to undo. All earlier rules are unchanged. The form was checked again in the official
documentation (code.claude.com/docs/en/permissions, read on 2026-12-25).*
