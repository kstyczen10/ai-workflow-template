# ADR-0005: Security and approval model

- Status: Accepted (direction); concrete configuration is verified and added in M3 and M4
- Date: 2026-12-20

## Context

Coding agents execute commands and edit files. The template must never use
unrestricted permissions, must never expose secrets, and must keep a human in
control of irreversible actions.

## Decision

Defense in depth with three layers, plus human approval gates.

1. **Permission rules** in a committed `.claude/settings.json`:
   - `allow`: read-only Git commands, `uv run pytest`, `uv run ruff`, edits in
     source, test, spec and docs folders.
   - `ask`: `git commit`, `git push` (without force), `gh pr create`, adding
     dependencies, edits to CI workflows, `.claude/` and `pyproject.toml`.
   - `deny`: reading `.env*` and secret files, force push, hard reset,
     recursive delete, `curl`/`wget`, web fetching by default.
   - Personal overrides live in `.claude/settings.local.json`, which is
     gitignored.
   - `bypassPermissions` is never used.
2. **Guard hooks**: a Python `PreToolUse` script that parses shell commands and
   blocks known dangerous patterns, because prefix-based permission rules can
   be bypassed (for example via `bash -c`).
3. **Isolation**: running the agent in a container is the recommended way to
   get a real sandbox.

Human approval gates: spec approval, plan approval, every commit and push, and
every merge. Agents never merge.

## Alternatives considered

- **Permissive defaults with documentation only**: violates the "no
  unrestricted permissions" requirement.
- **Hooks only, no permission rules**: hooks are code that can have bugs;
  rules are the native first line of defense.

## Consequences

- Neither rules nor hooks are a sandbox; the documentation states this openly.
- Hooks committed to a repository run code after cloning. Users must review
  `.claude/` before trusting a repository.
- [VERIFY] before M3/M4: permission rule syntax, hook event names, hook input
  JSON, exit-code semantics, and the shell used for hooks on Windows.

*Note (M10, 2026-12-25): the [VERIFY] item above is settled. The rule syntax was verified in M3
([ADR-0009](0009-claude-code-permission-policy.md)), the hook events, input, exit codes and the way hooks
start on Windows in M4 ([ADR-0010](0010-claude-code-hooks.md)). The list of rules above is the direction
of that time; the rules in force are in [security-model.md](../security-model.md).*
