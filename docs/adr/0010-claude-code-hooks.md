# ADR-0010: Claude Code hooks as a second guard layer

- Status: Accepted (M4, 2026-12-20)
- Refines: [ADR-0005](0005-security-and-approval-model.md), builds on [ADR-0009](0009-claude-code-permission-policy.md)

## Context

M3 permission rules match command text and project-relative paths. Its documented
gaps include reordered or wrapped commands (`git -C . push -f`,
`git push origin main --force`, `rm -fr`), Bash deletion other than `rm -rf`, and
secret files outside the project. Claude Code `PreToolUse` hooks run before every
tool call and can block it; a hook "allow" never overrides `deny` or `ask` rules
(official hooks documentation, read 2026-12-20).

## Decision

Add three Python hooks in `.claude/hooks/`, registered in `.claude/settings.json`:

| Hook | Event / matcher | Failure mode |
|---|---|---|
| `guard_shell.py` | PreToolUse, `Bash\|PowerShell` | Fail-closed |
| `protect_paths.py` | PreToolUse, `Read\|Edit\|Write\|MultiEdit\|NotebookEdit\|Grep` | Fail-closed |
| `format_python.py` | PostToolUse, `Edit\|Write\|MultiEdit` | Fail-open |

- **Stricter only.** Hooks block (exit 2) or stay silent (exit 0); they never print an
  `allow` decision. The M3 `permissions` block is unchanged (a test pins its hash).
- **Exec form.** `command: "uv"` with an explicit `args` list:
  `run --offline --no-sync --no-python-downloads --project ${CLAUDE_PROJECT_DIR} python -I <hook>`.
  No shell parses the arguments, so paths with spaces are safe; the same entry works on
  Windows and Linux. `--offline`, `--no-sync` and `--no-python-downloads` prevent
  installation and network access by uv; `-I` ignores `PYTHON*` variables and user
  site-packages.
- **Fail-closed guards.** Guards exit 2 on invalid input, unparseable commands,
  internal errors or a missing helper module; the registration adds
  `onFailure: "block"` (Claude Code 2.1.295+) for crashes, timeouts and a missing
  executable, and a 10 s timeout.
- **Fail-open formatter.** Always exits 0; formats only regular `.py`/`.pyi` files that
  resolve inside the project and are not protected or tool-managed paths; runs Ruff
  from the interpreter that runs the hook (the locked environment).
- **Standard library only** for the guards; tests enforce the allowed imports.

## Alternatives considered

- **Shell-form commands** (`"$CLAUDE_PROJECT_DIR"/...`): depend on Git Bash or `sh`
  quoting; exec form was verified to work on Windows and avoids quoting.
- **Direct `.venv` interpreter path**: differs between Windows (`Scripts/python.exe`) and
  Linux (`bin/python`), so one registration cannot serve both.
- **Fail-open guards**: a crashing guard would silently allow everything it was meant to stop.
- **Returning `allow` for known-safe commands**: would weaken M3 prompts; rejected.
- **Adding hooks to the coverage gate**: would change a quality gate; hooks are tested
  through subprocesses and their own tests instead.

## Review follow-up (PR #6)

The independent review found that paths were normalised before links were resolved
(missing protected-path decisions and a formatter selecting an unrelated file on
POSIX), that quoted shell paths with spaces were ignored, and that `realpath` was
called on network paths. Decisions:

- Resolve the path as given (physical form) and the collapsed path (logical form);
  check lexical, physical and logical forms; block, or skip for the formatter, when
  physical and logical differ.
- Resolve the deepest existing ancestor strictly and append only a missing tail;
  never fall back to the lexical form on errors. `..` in a missing tail,
  drive-relative paths and relative paths without an absolute working directory
  are rejected.
- Reject UNC, device and URL paths from their text before any file system call.
- Check quoted shell words with spaces as paths when they start like a path.

## Consequences

- Several M3 gaps are narrowed (see `docs/security-model.md`), but hooks remain
  text analysis, **not a sandbox**: variables, written-then-run scripts, interpreters
  (`python -c`) and subprocesses of allowed programs are not inspected.
- If `uv` or the project environment cannot start, guards block every shell and file
  tool call. Owner recovery: fix the environment, or start Claude Code with
  `--settings '{"disableAllHooks": true}'` (documented flag; not verified live).
- If `.venv` is missing, uv creates an empty one locally (no packages, no network);
  the guards still run, the formatter skips with a warning.
- Hooks run with the user's permissions, and in `-p`/SDK mode without a trust
  dialog; edits to `.claude/**` stay `ask` under the M3 policy.
