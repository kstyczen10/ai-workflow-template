# ADR-0008: Agent instruction files

- Status: Accepted
- Date: 2026-12-20

## Context

The template targets Claude Code and should also work with other coding agents.
Instructions loaded at session start consume context in every turn. Official
Claude Code documentation (memory page, read 2026-12-20) states that Claude
Code reads `AGENTS.md` itself only when no `CLAUDE.md` exists, that `@path`
imports load the imported file in full, and recommends `CLAUDE.md` files under
200 lines.

## Decision

- `AGENTS.md` is the single source of shared project rules: commands,
  conventions, testing, security, Git workflow, approval boundaries, milestone
  reporting and a document index.
- `CLAUDE.md` starts with `@AGENTS.md` and adds only Claude Code-specific
  guidance. It contains no other imports.
- Neither file imports other documents; they link to them, and agents read
  linked documents on demand.
- `CLAUDE.md` and `AGENTS.md` together stay within 200 lines.
- `tests/test_agent_instructions.py` enforces the budget, the import line, the
  absence of other imports, and valid relative links.
- Work is resumed from files (`docs/reports/LATEST.md`, roadmap, spec task
  lists), not from chat history.

## Alternatives considered

- **Only `CLAUDE.md`**: other agents would not find the rules.
- **Only `AGENTS.md`**: works for Claude Code while no `CLAUDE.md` exists, but
  leaves no place for Claude-specific guidance.
- **Symlink `CLAUDE.md` to `AGENTS.md`**: documented as an option, but
  discouraged on Windows by the same documentation.
- **Importing `docs/` files**: imports load in full, so this would put all
  documentation into every session.
- **`.claude/rules/` with path-scoped rules**: useful later for large
  repositories; unnecessary at the current size.

## Consequences

- Rules are written once; tool files stay short.
- Agents must follow the index to read detail, which costs a tool call but
  saves context in every turn.
- The line budget limits what can be added; new detail goes into linked documents.
