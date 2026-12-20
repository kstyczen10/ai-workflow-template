# ADR-0001: Record architecture decisions

- Status: Accepted
- Date: 2026-12-20

## Context

The template is meant to be reused and studied. Readers and coding agents need
to know not only what was decided but why, and which alternatives were rejected,
without reconstructing it from chat history.

## Decision

Record significant decisions as lightweight Architecture Decision Records in
`docs/adr/`, numbered `NNNN-short-title.md`, each with the sections Context,
Decision, Alternatives considered and Consequences.

An ADR is never rewritten after acceptance. A changed decision gets a new ADR
that marks the old one as `Superseded by ADR-NNNN`.

## Alternatives considered

- **Decisions in the README or a single design document**: grows without
  structure and loses the history of changed decisions.
- **Decisions only in pull request descriptions**: not versioned with the code
  and hard for agents to find.

## Consequences

- Each key decision costs a short document.
- Agents can be pointed at `docs/adr/` for rationale instead of receiving it in
  every prompt, which keeps the always-loaded context small.
