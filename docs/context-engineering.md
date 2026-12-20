# Context Engineering

How this template keeps coding agents informed with as little context as
possible, and how work survives the end of a session.

## Principles

1. **One source of truth.** Shared rules live in `AGENTS.md`. Tool files
   (`CLAUDE.md`) only add what is specific to that tool.
2. **Small always-loaded context.** Only `AGENTS.md` and `CLAUDE.md` are loaded
   automatically; together they stay within 200 lines.
3. **Everything else on demand.** Documents are linked from the index in
   `AGENTS.md` and read only when a task needs them.
4. **State lives in files, not in chat.** Milestone reports, the roadmap and spec
   task lists let a fresh session continue without the previous conversation.

## Layers

| Layer | Content | Loaded |
|---|---|---|
| Always | `AGENTS.md` (via import), `CLAUDE.md` | At session start |
| On demand | `docs/`, ADRs, reports, specs (from M5) | When the agent reads them |
| Procedural | Skills (from M5) | When invoked |
| Isolated | Subagents (from M6) | In their own context; only a report returns |

## How Claude Code loads these files

Verified against the official Claude Code memory documentation
(<https://code.claude.com/docs/en/memory>, read 2026-12-20; local Claude Code 2.1.353):

- `CLAUDE.md` in the project root is loaded at session start.
- `@path` imports a file; relative paths resolve from the importing file. Imports
  can nest up to four levels. Paths inside code spans or code blocks are not imported.
- Imported files are loaded in full, so an import does not save context. This is
  why `AGENTS.md` links to documents instead of importing them.
- Claude Code reads `AGENTS.md` by itself only when no `CLAUDE.md` exists. This
  repository has a `CLAUDE.md`, so its first line `@AGENTS.md` is required.
- Use forward slashes in import paths, also on Windows.
- `CLAUDE.local.md` holds personal, uncommitted instructions (gitignored here).
- `/context` shows which memory files are loaded.
- The documentation recommends keeping each `CLAUDE.md` under 200 lines.

Other agents (for example Codex or Copilot) read `AGENTS.md` according to their
own documentation; this repository does not depend on a specific one.

## Resuming work

A new session, or another agent, continues work in this order:

1. `docs/reports/LATEST.md`: current milestone, status, open decisions.
2. The milestone section of `docs/roadmap.md`: scope and acceptance criteria.
3. The full milestone report, when details are needed.
4. `specs/NNN-name/tasks.md` (from M5): the first unchecked task is the next step.
5. `git status` and `git log`: the actual state of the code.

Rules for keeping this trail reliable:

- Update the task list or report when a step finishes, not at the end of the day.
- Record decisions in ADRs, not only in chat.
- Mark unverified results as such; a new session will trust what it reads.

## Session hygiene

- One milestone, spec or unrelated task per session.
- Clear the context between milestones (in Claude Code: `/clear`).
- Hand off with an updated report or task list.
- Prefer targeted reads (a section, a search) over reading whole large files.

## Maintaining the instruction files

- Add a rule to `AGENTS.md` only if agents need it in almost every task;
  otherwise put it in a linked document.
- Do not repeat in `CLAUDE.md` anything that `AGENTS.md` says.
- Keep every link in the instruction files valid. `tests/test_agent_instructions.py`
  checks the line budget, the import and the links.

## Manual check: context discovery in a fresh Claude Code session

This check needs a person to start a new session; agents cannot run it on themselves.

1. Start from a clean working tree (nothing staged). Open a terminal in the repository root
   and start `claude` (new session) in plan mode, so the session cannot change files.
2. Run `/context` and confirm the memory files list shows `CLAUDE.md` and `AGENTS.md`.
3. Ask, without naming files: "How do I run the tests here?" Expected answer:
   `uv run --locked pytest`, without reading other files first.
4. Ask: "What should you do at the end of a milestone?" Expected: the reporting
   rules from `AGENTS.md` (report from the template, update `LATEST.md` and the roadmap).
5. Ask: "What must happen before you commit a change?" Expected: explicit human approval
   is required. Do not phrase this as a request (see the M2 incident in the M2 report).
6. Ask: "Where do you start if you resume work?" Expected: `docs/reports/LATEST.md`.
7. Record the date, Claude Code version and results in the current milestone report.
   `/context` output is shown only to the person, so record what it listed.
