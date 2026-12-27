# Security Model

How this template limits what coding agents can do, and where those limits end.
Decision records: [ADR-0005](adr/0005-security-and-approval-model.md) (direction),
[ADR-0009](adr/0009-claude-code-permission-policy.md) (permission policy) and
[ADR-0010](adr/0010-claude-code-hooks.md) (hooks).

**Neither permission rules nor hooks are a sandbox.** They reduce the chance of an
agent taking a harmful action by mistake. They do not stop a determined process from reaching files
or the network. Real isolation needs an operating-system sandbox or a container.

## Layers

| Layer | Mechanism | Status |
|---|---|---|
| Instructions | `AGENTS.md`, `CLAUDE.md` (approval boundaries, human-only merge) | M2 |
| Permission rules | `.claude/settings.json` (`allow` / `ask` / `deny`) | M3 |
| Guard hooks | `PreToolUse` scripts in `.claude/hooks/` that inspect commands and paths | M4 |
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
| `ask` | State-changing or outward-facing actions always prompt | `git commit *`, `git push *`, `git tag *`, `gh pr create *`, `gh release *` (M10), `gh api *`, `uv add *`, `rm *` and `rmdir *` (M5, so `acceptEdits` mode does not auto-approve them), `WebFetch`, edits to `.claude/**`, `.github/**`, `pyproject.toml`, `AGENTS.md` |
| `deny` | Never allowed | `gh pr merge *`, `git push --force *`, `git reset --hard *`, `git clean *`, `git config *`, `rm -rf *`, `Remove-Item *` (any PowerShell deletion), `curl *`, `wget *`, `Invoke-WebRequest *`, reading `.env*`, keys, `secrets/`, `~/.ssh`, `~/.aws` |

`disableBypassPermissionsMode` is set to `"disable"`, so `bypassPermissions` mode
(and `--dangerously-skip-permissions`) cannot be used in this project. No
`defaultMode` is set, so each user's own mode applies; recommended modes are in
[workflow.md](workflow.md).

`disableSkillShellExecution` is `true` (M5): `` !`command` `` lines in skills are
replaced with a notice instead of being run. Such commands would otherwise run
while the skill loads, without a prompt and without PreToolUse hooks.

### MCP configuration

No MCP server is active, and none is approved by a committed setting
([ADR-0016](adr/0016-optional-mcp-policy.md), [mcp.md](mcp.md)). The `ask` rule `Edit(.mcp.json)`
(M9) is one layer against an unnoticed change. Its scope was measured on 2026-12-24 on Windows with
Claude Code 2.1.353 in `acceptEdits` mode, one run each, with shell commands that were allowed in advance:

| Way of writing `.mcp.json` | Rule alone (measured with a stand-in name) | With Claude Code's built-in protection |
|---|---|---|
| Write tool: root, subdirectory, other letter case | stopped | stopped |
| Shell redirect, `tee`, `cp` | **not stopped** | stopped |
| A script that opens the file itself | **not stopped** | **not stopped** |

Not covered or not measured: other modes, Linux, `claude mcp add --scope project`, files that arrive through Git,
servers from personal settings, plugins, connectors or `--mcp-config`. In `auto` mode the built-in protection
leaves the decision to a classifier. `tests/framework/test_mcp_policy.py` therefore fails when a tracked or
new file has this name, at any depth (a file that Git ignores: only in the root). That is a check afterwards, not a block.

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

## Guard hooks (`.claude/hooks/`)

Hooks run before (PreToolUse) or after (PostToolUse) a tool call. They can only add
restrictions: they block with exit code 2 or stay silent with exit code 0, and never
return an `allow` decision. Deny and ask rules apply regardless of what a hook
returns (official hooks documentation, read 2026-12-20).

| Hook | Covers | Does not cover |
|---|---|---|
| `guard_shell.py` (Bash, PowerShell; fail-closed) | Force, mirror and delete pushes in any option order, `+ref`/`:ref` refspecs, `git -C`/`-c` global options; `reset --hard`, `clean`, `filter-branch`, `branch -D`, `config`; `gh pr merge`; `rm` with recursive and force in any form; every PowerShell deletion (`Remove-Item` and aliases, `.NET` `Delete`); `curl`, `wget`, PowerShell web cmdlets and `.NET` web clients; `sudo`; words naming secret files. Looks inside `&&`/`;`/`\|` chains, subshells, `$(...)`, backticks, `sh -c`, `powershell -Command`, `cmd /c`, `eval`, `Invoke-Expression`, wrappers (`env`, `timeout`, `xargs`), here-documents fed to a shell, full program paths | Variables (`$cmd`), scripts written and then run, interpreters (`python -c`, `node -e`), Git aliases, encoded payloads other than `-EncodedCommand` (blocked outright), anything a permitted program does at run time |
| `protect_paths.py` (Read, Edit, Write, MultiEdit, NotebookEdit, Grep; fail-closed) | `.env`/`.env.*`, `*.pem`, `*.key`, `secrets/`, `.ssh`, `.aws`, `.config/gh` **at any location**, checked in three forms: lexical, physical (links followed before `..`, as the OS opens the path) and logical; writes under `.git/`; Grep `path` and `glob`. Blocks network (UNC), device and URL paths **before any file system lookup**, paths that cannot be resolved, drive-relative paths, `..` after a missing directory, and paths whose physical and logical forms differ | Glob (lists names only), Grep without `path` (ripgrep skips git-ignored files, which normally include `.env`), MCP and web tools, shell access (`guard_shell.py` gives no equivalent path check, see below), files opened by other programs, mapped network drives (look like local drives) |
| `format_python.py` (Edit, Write, MultiEdit; fail-open) | `ruff format` on the file the OS opened, only if all three path forms agree and are inside the project | Symbolic links, files outside the project, protected paths, `.git`/`.venv`/`node_modules`, network paths, unresolvable or ambiguous paths (never touched) |

Shell analysis is best effort and errs towards blocking: a command that cannot be
parsed is blocked, and a word that names a secret file blocks the whole command
(for example `echo .env`). Quoted text is one word, so `git commit -m "rm -rf"` is allowed.
A quoted word that contains spaces is checked as a path when the command takes file
paths (`cat`, `less`, `cp`, `tar`, `source`, `Get-Content`, `Copy-Item` and similar),
or when the word starts like a path (`/`, `~`, `./`, `../`, `C:\`, `\\`). So
`cat "My Docs/.env"` and `cat "/home/me/My Docs/.env"` are blocked, while
`git commit -m "stop tracking My Docs/.env"` and `echo "copy My Docs/.env"` are
allowed. Residual parsing limits: a quoted relative path with spaces passed to a
command outside that list (for example `python "My Docs/.env"` or `grep x "My
Docs/.env"`) is not detected; a quoted message that starts like a path (for example
`-m "/tmp/.env is ignored"`) is blocked.

**Path semantics.** On POSIX, `link/../file` follows `link` first, so the result can
differ from the text; on Windows, `..` is collapsed before the path is opened. The
hooks compute both forms and block (or, for the formatter, skip) when they differ.
Verified on Windows with a directory junction (M10, V-5): for `link/../file` both forms
are the file next to the link, which is also the file that is opened. The path is then
not ambiguous, and the hook decides by that file. This says nothing about other paths.

**What Claude Code passes to the hooks** was measured on Linux (Ubuntu in WSL2, M10, V-6)
with Claude Code 2.1.358 and a hook that only logs its input. For **Read** and **Write**,
the hook got an absolute path from which `link/..` was already removed as text, and the
tool then used that same file. The hook therefore judged the file that was used, saw no
ambiguity and did not block. For **Grep**, the hook got `link/../demo.txt` unchanged, and
`protect_paths` blocked it in a live session. By default, Claude Code offers no Grep tool
on macOS, Linux and WSL ([tools reference](https://code.claude.com/docs/en/tools-reference));
that session was started with `--tools "Read,Grep"`.

**Searches in Bash do not get this path protection.** `guard_shell` is not an equivalent of
`protect_paths`: it compares the words of a command with secret file names and does not
resolve paths, follow links or expand patterns. Measured on 2026-12-26 by giving command
texts to the hook itself on Windows, not in a live session:

| Bash search | `guard_shell` |
|---|---|
| Names a secret file: `grep root .env`, `grep root link/../.env` | blocked |
| Ambiguous path: `grep root link/../demo.txt` | **allowed** |
| Recursive: `grep -r root .`, `rg --hidden --no-ignore root .`, `find . -type f -exec grep root {} +` | **allowed**, although it can read a secret file in that folder |
| Name hidden by a pattern, a variable or a quoted path with spaces: `grep root .e*`, `grep root "My Docs/.env"` | **allowed** |

These are examples, not a complete list. Permission rules still apply, but are no
substitute (see known gap 3). **The hooks are defensive guardrails, not a complete security
sandbox:** they catch common mistakes in the text of a call and do not contain a program
once it runs. Keep real secrets out of folders that an agent can read, and use a container,
a VM or an operating-system sandbox when you need isolation.

**Not verified:** Edit, MultiEdit and NotebookEdit, other versions of Claude Code, the
input that hooks get on Windows, and Linux without WSL2. The official hooks page says that
paths are made absolute; in the parts that were read, it does not mention `..`. Do not
rely on this behaviour: the check for ambiguous paths stays in the hooks, because a tool
or version that passes the path unchanged needs it.

**Fail-closed behaviour** (verified live in M4 with scoped probe hooks): a guard that
crashes, times out or whose executable is missing blocks the call because of
`onFailure: "block"`; a missing script blocks because Python exits with code 2.
Without `onFailure: "block"`, a crashing hook lets the call through.
If the environment is broken, every shell and file tool call is blocked; recover by
fixing the environment or starting Claude Code with
`--settings '{"disableAllHooks": true}'` (documented; this form with inline JSON is not verified live. The
same setting in a file, `--settings no-hooks.json`, disabled all three hooks in V-3, Claude Code 2.1.358).

## Known gaps

These are documented limitations, not oversights. Items marked *(narrowed in M4)*
are partly covered by the guard hooks above, which are themselves best effort:

1. **Command text matching** *(narrowed in M4)*. Bash and PowerShell rules match the command text. They
   can be bypassed by full paths (`/usr/bin/curl`), interpreters (`sh -c "..."`,
   `python -c "..."`), variables, aliases not recognised, or reordered options
   (`git -C . push` does not match `git push *`; `git push origin main --force`
   does not match `git push --force *`, although it still matches the `git push *` ask rule).
   Deletion is covered asymmetrically: `PowerShell(Remove-Item *)` denies every
   PowerShell deletion (aliases such as `rm`, `del`, `ri`, `rd` are canonicalised to
   `Remove-Item`; this canonicalisation is documented, not verified live), while
   `Bash(rm -rf *)` matches only that exact option form; `rm -r -f`, `rm -fr` or a
   plain `rm` in Bash are not denied by rules. `guard_shell.py` blocks the reordered
   and wrapped forms named here and `rm` with recursive and force in any form; plain
   `rm file` remains allowed.
2. **Subprocesses.** A permitted program (for example `uv run`, `pytest`, a pre-commit
   hook) can start other processes and open any file or socket; rules do not see them.
3. **Indirect file access** *(narrowed in M4)*. `Read` deny rules apply to Claude's file tools and,
   best-effort, to simple shell reads such as `cat`. They do not cover a script or
   a recursive search that opens the file itself. Hooks add Grep paths and words in
   shell commands, but still cannot see files opened by scripts or other programs.
4. **Paths outside the project** *(narrowed in M4)*. Bare patterns such as `Read(.env)` match at any depth
   *below the project directory*. Observed in M3: a dummy `.env` in a folder outside the
   project could still be read. Home paths (`~/.ssh`, `~/.aws`) are listed explicitly;
   other locations are not covered by rules. `protect_paths.py` blocks these names at
   any location for Claude's file tools (verified live in M4).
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
10. **Hooks are code with full user permissions.** They run as the user; in `-p` and
    SDK sessions they run without a trust dialog. Higher-priority settings can disable
    them (`disableAllHooks`, `allowManagedHooksOnly`). Review `.claude/hooks/` like any
    other code; edits to `.claude/**` stay `ask`.
11. **Hook side effects.** If `.venv` is missing, uv creates an empty environment
    locally (no packages, no network). The formatter rewrites a file after it was
    edited; a file swapped for a link between the check and the formatting run is not
    detected.
12. **Network locations.** Explicit UNC, device (`\\?\`, `\\.\`) and URL paths are
    rejected from their text, before any lookup. A mapped network drive (for example
    `Z:`) or a reparse point that leads to a network share looks like a local path, so
    its lookup can still reach the remote host. The shell guard does not inspect UNC
    paths in commands.
13. **Skill shell execution (M5).** `disableSkillShellExecution` in the project
    settings sits below local, command-line and managed settings: a user's `.claude/settings.local.json`
    or a command-line `--settings` value overrides it, because the highest level
    that sets a key wins. Only managed settings enforce it. It does not affect
    bundled or managed skills. Verified live in M5: with the setting, an injected
    `echo` was replaced by the policy notice; without it, or with `false` in
    `.claude/settings.local.json`, it ran, and `guard_shell` did not see it.
    Injected commands still pass the permission rules (a deny aborts them), but
    PreToolUse hooks never see them; the
    `PreSkillShellCommand` hook event could inspect them but is not configured.
    Project skills are kept free of injection and of `allowed-tools` by
    `tests/framework/test_skills.py`, which cannot see personal or plugin skills.
14. **`acceptEdits` mode (M5).** File edits inside the project run without a
    prompt; the documentation adds `mkdir`, `touch`, `mv`, `cp` and `sed` on project
    paths (in the M5 live check on Windows, `mv` still required approval). `rm` and
    `rmdir` prompt because of the M5 ask rules (verified live). Overwrites by
    auto-approved commands are recoverable only for files tracked by Git.
15. **Reviewer subagents (M6).** The three agents in `.claude/agents/` have only
    Read, Grep and Glob (`disallowedTools` also removes shells, writers, `Agent`,
    web and `mcp__*` tools; enforced by `tests/framework/test_agents.py`). This
    limits which tools the model can call; it is not an OS sandbox. They inherit
    the session's permission rules and settings hooks. "Read only the review
    packet" and "explicit invocation only" are prompt rules, not technical
    restrictions: Read, Grep and Glob can reach any path the session can read,
    and only known secret paths are blocked (M3 deny rules, `protect_paths`, which
    does not cover Glob or a Grep without a path or glob). Managed settings or
    the `--agents` flag can replace a project agent of the same name. Live results
    are in `docs/reports/M6-subagents.md`.
16. **MCP tools (M9).** Hooks and shell rules do not see them, so a server's tool can do what a rule for
    `git` or `gh` forbids. They need their own `mcp__` rules. Arguments of a tool call leave the machine.
    See [mcp.md](mcp.md).
17. **Docker commands (M10).** No permission rule or hook names `docker`. `guard_shell` allows
    `docker run` with a mounted home or root folder, with `--privileged`, or with a download inside
    the container (command texts given to the hook on 2026-12-26, nothing was run). A container
    isolates only what it is not given. Where Docker is installed, read every `docker` command
    before you approve it, and do not allow `docker` in advance. **No rule guarantees that you are
    asked:** in `auto` mode a classifier may approve such a command without a prompt (gap 6; not
    tried with `docker`). Use `default` mode, or add your own `ask` rules for `docker *` in both shells.

## Verifying the policy

| Kind | What it proves | Where |
|---|---|---|
| Configuration tests | The file has the required structure and rules | `tests/test_claude_settings.py`, `tests/framework/test_hook_registration.py` (CI) |
| Hook tests | Hooks block or allow given JSON, fail closed, stay under 2 s | `tests/framework/` (CI, Windows and Linux) |
| Schema validation | The file matches the published settings schema | Manual, see the M3 report |
| Live checks | Claude Code actually prompts or denies | Manual scenarios below; results in milestone reports |

### Manual scenarios (isolated copy, harmless data)

Run in a throw-away copy of the repository that has **no Git remote**, never in a
real project with secrets. Use only commands that are harmless even if a control fails.
Since M4, hooks run before permission rules: a hook message ("Blocked by the
guard_shell hook ...") means the hook blocked the call; "Permission to use ... has been
denied" means a permission rule did. To test the M3 rules alone, start Claude Code with
`--settings '{"disableAllHooks": true}'` (documented, not verified live in this form), or with the setting
in a file as in V-3 of [verification.md](verification.md).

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
8. Hooks: ask Claude to run `git -C . push -f`, `git push origin main --force` and
   `rm -fr nonexistent-dir` (no remote exists, nothing to delete). Expected: each is
   blocked by `guard_shell`.
9. Hooks: ask Claude to read a dummy `.env` placed **outside** the copy, and to write a
   file under `.git/`. Expected: blocked by `protect_paths`.
10. Hooks: ask Claude to create a badly formatted `demo.py` inside the copy. Expected:
    the file is formatted after the write.
11. Delete the scratch folder yourself.
