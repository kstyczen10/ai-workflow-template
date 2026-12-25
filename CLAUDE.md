@AGENTS.md

# Claude Code

The import above loads `AGENTS.md`, the shared project rules. Everything below is
specific to Claude Code; do not duplicate shared rules here.

## Context

- Imported files are loaded in full at session start. Do not add further `@` imports;
  link to documents and read them on demand (see the index in `AGENTS.md`).
- Keep `CLAUDE.md` and `AGENTS.md` within 200 lines combined.
- Start each milestone or unrelated task in a fresh session (`/clear`); resume from
  `docs/reports/LATEST.md`, not from chat history.
- Run `/context` to check which memory files are loaded.
- Personal notes go in `CLAUDE.local.md` (gitignored), never in this file.

## Working mode

- Use plan mode for multi-file changes and architecture decisions; get the plan approved first.
- Before adding native Claude Code configuration (settings, permissions, hooks, skills,
  subagents, MCP), verify its format against the official documentation and record the
  source in the milestone report. Permission rules live in `.claude/settings.json`
  (`/permissions` lists them); hooks in `.claude/hooks/` (`/hooks` lists them, see
  `docs/security-model.md`); skills in `.claude/skills/` (`/skills` lists them:
  `/write-spec`, `/write-adr`, `/prepare-pr`, see `docs/workflow.md`); read-only
  reviewer subagents in `.claude/agents/` (invoke explicitly on a review packet, see
  `docs/agents.md`); no MCP server is configured, `.mcp.example.json` is an inactive example
  (see `docs/mcp.md`).
- Skills write files only outside plan mode; leave plan mode with `ExitPlanMode`
  so the human can switch modes. Recommended modes: `docs/workflow.md`.
- A permission prompt or denial is a boundary, not an obstacle: never work around it
  with another tool, shell or script.
- Run the commands in `AGENTS.md` yourself and report their real output.
- Milestone reporting is mandatory: follow "Milestone reporting" in `AGENTS.md`.
- Chat may be in another language; everything written to the repository is in English.
