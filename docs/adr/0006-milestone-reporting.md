# ADR-0006: Mandatory milestone reporting

- Status: Accepted
- Date: 2026-12-20

## Context

Milestones are implemented with AI assistance and reviewed by humans and,
potentially, by other AI agents. Reviewers need a reliable, uniform record of
what was done, what was verified and what still needs a decision, without
reading the whole conversation or diff.

## Decision

Every milestone, starting with M0, ends with a Markdown report:

- Reports live in `docs/reports/`, one file per milestone named
  `M<N>-<short-name>.md`, created from `docs/reports/REPORT_TEMPLATE.md`.
- `docs/reports/LATEST.md` is updated at the end of each milestone. It is
  concise and self-contained so another AI agent can review the milestone from
  it alone, and it links to the full report.
- Previous reports are preserved. They are only edited to fix a factual error,
  with a note saying so.
- Reports are written in English, distinguish **[Verified]** results (observed
  output) from **[Assumed]** ones, never contain fabricated results, and never
  contain credentials, tokens or secrets.
- Each report covers the 15 sections defined in the template.
- The requirement is restated in `AGENTS.md` and `CLAUDE.md` when they are
  created (M2), so every agent session sees it.

## Alternatives considered

- **Pull request descriptions only**: not versioned with the code, lost when
  the hosting platform changes, harder for agents to find.
- **A single growing CHANGELOG**: records what changed, not the decisions,
  verification evidence and open questions a reviewer needs.

## Consequences

- Each milestone costs one report; the template keeps it fast.
- The report is part of the milestone's definition of done and of its pull request.
- Reports are written before commits exist, so the git section may show
  uncommitted work; this is updated in `LATEST.md` when the state changes.
