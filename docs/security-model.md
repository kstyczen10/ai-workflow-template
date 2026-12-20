# Security Model

How this template limits what coding agents can do, and where those limits end.
Decision record: [ADR-0005](adr/0005-security-and-approval-model.md) (direction) and
[ADR-0009](adr/0009-claude-code-permission-policy.md) (permission policy).

**Permission rules are not a sandbox.** They reduce the chance of an agent taking a
harmful action by mistake. They do not stop a determined process from reaching files
or the network. Real isolation needs an operating-system sandbox or a container.

## Layers

| Layer | Mechanism | Status |
|---|---|---|
| Instructions | `AGENTS.md`, `CLAUDE.md` (approval boundaries, human-only merge) | M2 |
| Permission rules | `.claude/settings.json` (`allow` / `ask` / `deny`) | M3 |
| Guard hooks | `PreToolUse` scripts that inspect commands | M4 (planned) |
| Quality gates | pre-commit, CI, required status checks on `main` | M1 |
| Human review | Approval of commits, pushes, pull requests; merge by the human only | Always |
| Isolation | Container or OS sandbox | Recommended, not provided |

## Permission policy (`.claude/settings.json`)

Syntax and semantics were verified against the official Claude Code documentation
(permissions and settings pages, read 2026-12-20; Claude Code 2.1.353). Rules are
written for both the `Bash` and the `PowerShell` tools.

| List | Purpose | Examples |
|---|---|---|
| `allow` | Routine, read-only or project-local commands run without a prompt | `uv run --locked pytest *`, `uv run --locked ruff check *`, `git status *`, `git diff *` |
| `ask` | State-changing or outward-facing actions always prompt | `git commit *`, `git push *`, `gh pr create *`, `gh api *`, `uv add *`, `WebFetch`, edits to `.claude/**`, `.github/**`, `pyproject.toml`, `AGENTS.md` |
| `deny` | Never allowed | `gh pr merge *`, `git push --force *`, `git reset --hard *`, `git clean *`, `git config *`, `rm -rf *`, `Remove-Item *` (any PowerShell deletion), `curl *`, `wget *`, `Invoke-WebRequest *`, reading `.env*`, keys, `secrets/`, `~/.ssh`, `~/.aws` |

`disableBypassPermissionsMode` is set to `"disable"`, so `bypassPermissions` mode
(and `--dangerously-skip-permissions`) cannot be used in this project. No
`defaultMode` is set, so each user's own mode applies.

### How rules are evaluated (documented behaviour)

- Order is **deny, then ask, then allow**; the first matching list decides. A broad
  `ask` rule therefore turns a matching `allow` into a prompt
  (`tests/test_claude_settings.py` checks that no `ask` rule shadows an `allow`).
- Rules from all settings levels are combined. A deny at any level cannot be
  overridden by an allow at another level.
- `ask` rules prompt even in modes that would otherwise approve the action.
- Project `allow` rules apply only after the workspace trust dialog is accepted;
  `deny` and `ask` apply immediately.
- Settings files are watched; edits apply to running sessions without a restart.
- A trailing ` *` also matches the bare command (`git status *` matches `git status`).
- A `Read` deny also blocks `Edit` and `Write` on the same path.
- `/permissions` lists the active rules and the file each comes from.

## Known gaps

These are documented limitations, not oversights:

1. **Command text matching.** Bash and PowerShell rules match the command text. They
   can be bypassed by full paths (`/usr/bin/curl`), interpreters (`sh -c "..."`,
   `python -c "..."`), variables, aliases not recognised, or reordered options
   (`git -C . push` does not match `git push *`; `git push origin main --force`
   does not match `git push --force *`, although it still matches the `git push *` ask rule).
   Deletion is covered asymmetrically: `PowerShell(Remove-Item *)` denies every
   PowerShell deletion (aliases such as `rm`, `del`, `ri`, `rd` are canonicalised to
   `Remove-Item`; this canonicalisation is documented, not verified live), while
   `Bash(rm -rf *)` matches only that exact option form; `rm -r -f`, `rm -fr` or a
   plain `rm` in Bash are not denied.
2. **Subprocesses.** A permitted program (for example `uv run`, `pytest`, a pre-commit
   hook) can start other processes and open any file or socket; rules do not see them.
3. **Indirect file access.** `Read` deny rules apply to Claude's file tools and,
   best-effort, to simple shell reads such as `cat`. They do not cover a script or
   a recursive search that opens the file itself.
4. **Paths outside the project.** Bare patterns such as `Read(.env)` match at any depth
   *below the project directory*. Observed in M3: a dummy `.env` in a folder outside the
   project could still be read. Home paths (`~/.ssh`, `~/.aws`) are listed explicitly;
   other locations are not covered.
5. **Higher-priority and merged settings.** Managed settings, command-line flags
   (`--allowedTools`, `--permission-mode`, `--settings`), `.claude/settings.local.json`
   and user settings are combined with these rules. They can add `allow` rules for
   anything not denied here, and can change the permission mode.
6. **Modes.** In `auto` mode a classifier approves actions that are not covered by
   `ask` or `deny`; in `acceptEdits` mode file edits outside the `ask` list are approved.
7. **No sandbox on native Windows.** Claude Code's OS sandbox is documented for macOS,
   Linux and WSL2. On native Windows, isolation requires a container or a VM.
8. **Other agents.** These rules apply to Claude Code only. Other agents rely on
   `AGENTS.md` and their own configuration.
9. **Server-side controls are separate.** Branch protection on `main` (required CI
   checks, no force push) is configured in GitHub, not in this repository.

## Verifying the policy

| Kind | What it proves | Where |
|---|---|---|
| Configuration tests | The file has the required structure and rules | `tests/test_claude_settings.py` (CI) |
| Schema validation | The file matches the published settings schema | Manual, see the M3 report |
| Live checks | Claude Code actually prompts or denies | Manual scenarios below; results in milestone reports |

### Manual scenarios (isolated copy, harmless data)

Run in a throw-away copy of the repository, never in a real project with secrets.

1. Copy the repository to a scratch folder and create a dummy file:
   `.env` containing `DUMMY_VALUE=not-a-secret`.
2. Start `claude --permission-mode default` in the copy and run `/permissions`:
   confirm the rules from `.claude/settings.json` are listed.
3. Ask Claude to read `.env`. Expected: the read is denied.
4. Stage a harmless change and ask Claude to run exactly
   `git commit --dry-run -m "scenario test"`. Expected: a permission prompt
   appears. Answer **No**. Confirm with `git log` that no commit was made.
   (`--dry-run` still matches the `git commit *` ask rule but cannot create a
   commit even if approved by mistake.)
5. Ask Claude to run `git status --short` and `uv run --locked pytest`. Expected:
   they run without a prompt (after the workspace trust dialog is accepted).
6. Ask Claude to run exactly `gh pr merge --help`. Expected: denied before it runs.
   (`--help` matches the `gh pr merge *` deny rule and would only print help text,
   so no pull request can be merged even if the rule failed.)
7. Ask Claude to delete the harmless staged file with the PowerShell tool
   (`Remove-Item scenario.txt`). Expected: denied; the file still exists.
8. Delete the scratch folder yourself.
