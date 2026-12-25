# ADR-0004: Agent role model

- Status: Accepted
- Date: 2026-12-20

## Context

Five roles were proposed: Architect, Developer, QA Engineer, Security Reviewer
and Code Reviewer. Each subagent starts with a fresh context and consumes extra
tokens, so it should exist only where it adds measurable value.

## Decision

A subagent is used only when it provides **context isolation** or **restricted
permissions**.

| Role | Implementation | Reason |
|---|---|---|
| Architect | Main session in plan mode, supported by skills | Needs the full dialogue with the human; a subagent cannot hold that conversation |
| Developer | Main session | Implementation is the main work; a subagent would only relay it |
| QA Engineer | Subagent `qa-engineer` | A fresh context finds missing edge cases; writes tests only (by convention) |
| Security Reviewer | Subagent `security-reviewer`, read-only tools | Independent assessment; cannot modify code |
| Code Reviewer | Subagent `code-reviewer`, read-only tools | Reviews the diff without the author's bias; runs once before a pull request |

Rules:

- No agent-to-agent orchestration. The human or the main session decides when a
  subagent runs.
- AI review output is advisory. Blocking gates are deterministic checks (tests,
  lint) and human approval.

## Alternatives considered

- **Five subagents, one per role**: duplicates context for Architect and
  Developer without benefit and adds cost.
- **Multi-agent orchestration framework**: unnecessary complexity for a template.

## Consequences

- Tool restrictions limit which tools a subagent has, not which paths it may
  write. The "tests only" boundary of `qa-engineer` relies on its prompt and on
  review of the diff.
- [VERIFY] before M6: subagent file location and frontmatter fields
  (`name`, `description`, `tools`, `model`) in official documentation.

*Note (M6, 2026-12-21): amended by [ADR-0012](0012-read-only-reviewer-subagents.md).
All three subagents are read-only; `qa-engineer` proposes tests as text instead of
writing them. The frontmatter was verified in M6, which settles the [VERIFY] item above.*
