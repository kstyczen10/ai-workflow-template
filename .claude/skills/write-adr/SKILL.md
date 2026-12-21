---
name: write-adr
description: Create a new Architecture Decision Record in docs/adr/ from docs/adr/TEMPLATE.md with the next free number and status Proposed. Manual use only.
argument-hint: <decision title>
disable-model-invocation: true
---

# Write an Architecture Decision Record

Arguments: `$ARGUMENTS` is the decision title. If it is missing, stop and ask for it.

Rules for ADRs are in
[ADR-0001](../../../docs/adr/0001-record-architecture-decisions.md): an accepted ADR
is never rewritten; a changed decision gets a new ADR.

## 1. Leave plan mode before writing

If plan mode is active, prepare the full ADR without writing, present it with
`ExitPlanMode` so the human can explicitly switch out of plan mode, and write the
file only after plan mode has ended.

## 2. Choose the number and file name

- List `docs/adr/`. The number is one higher than the highest `NNNN-` prefix,
  written with four digits. `TEMPLATE.md` is not numbered.
- File name: `NNNN-<title in lowercase words joined by hyphens>.md`.
- If an ADR on the same decision already exists, stop and ask whether to
  supersede it instead.

## 3. Write the ADR

- Template: [docs/adr/TEMPLATE.md](../../../docs/adr/TEMPLATE.md). Keep every heading
  in the same order: Context, Decision, Alternatives considered, Consequences.
- `Status: Proposed`, today's date, and `Related:` naming the spec
  (`specs/NNN-name/`), milestone or `N/A`.
- Write facts from the conversation, the spec and the code. Ask about anything
  missing instead of inventing it. List at least one rejected alternative.

## 4. Superseding an existing ADR

- Never edit the body of an accepted ADR.
- When the new ADR replaces one, write `Supersedes ADR-NNNN` in `Related:` and
  propose the one-line status change `Status: Superseded by ADR-NNNN` for the old
  ADR. Apply it only after the human explicitly approves that change.

## 5. Finish

- Report the file path. The status stays `Proposed`; only the human accepts an
  ADR (approval point H2 in `docs/workflow.md`).
- If `AGENTS.md`, `docs/architecture.md` or a spec should link the ADR, list those
  places; do not edit `AGENTS.md` without approval.
- Never commit, push or open a pull request from this skill.
