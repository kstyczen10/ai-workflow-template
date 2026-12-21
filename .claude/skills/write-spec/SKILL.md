---
name: write-spec
description: Create or update one stage (spec, plan or tasks) of a feature specification in specs/NNN-short-name/ from the templates in specs/_template/. Manual use only.
argument-hint: <short-name> [spec|plan|tasks]
disable-model-invocation: true
---

# Write a specification stage

Arguments: `$ARGUMENTS`. The first word is the feature short name (lowercase words
joined by hyphens). The second word is the stage: `spec` (default), `plan` or `tasks`.
If the short name is missing or invalid, stop and ask for it.

Read [specs/README.md](../../../specs/README.md) first. It defines the layout,
statuses and traceability rules this skill follows.

## 1. Leave plan mode before writing

This skill writes a file. If plan mode is active:

1. Prepare the full content first, without writing anything.
2. Present it with `ExitPlanMode` so the human can review it and explicitly switch
   out of plan mode.
3. Write the file only after plan mode has ended. If the human keeps plan mode,
   write nothing.

## 2. Find the feature directory

- List `specs/` and look for directories named `NNN-<short-name>`.
- `spec` stage: if exactly one matching directory exists, reuse it. If none exists,
  create `specs/NNN-<short-name>/`, where `NNN` is one higher than the highest
  existing three-digit prefix (`001` if there is none).
- `plan` and `tasks` stages: exactly one matching directory must already exist.
  Never create a new directory for these stages.
- More than one matching directory, or a similar but different name: stop and ask
  which one to use.

## 3. Check the stage preconditions

- `plan` requires `spec.md` with status `Approved (...)`.
- `tasks` requires `plan.md` with status `Approved (...)`.
- If a precondition fails, stop, name the missing approval and write nothing.

## 4. Never overwrite an approved document

If the target file already exists:

- Status `Draft`: update it in place. Keep existing IDs stable and summarise
  what changed.
- Any other status (`Approved`, `Implemented`, `In progress`, `Done`,
  `Superseded`): stop and ask the human for explicit permission to change it.
  Write nothing without that permission. With permission, set the status back to
  `Draft` and add the reason, the date and the human's words to `## Approval`.
- Reopening an approved spec also reopens its approved plan and tasks (and an
  approved plan its tasks): name them, and with the same permission set them back
  to `Draft` too. They need a new approval afterwards.

## 5. Write the stage

- Template: `specs/_template/<stage>.md`. Keep every heading in the same order.
- Replace `NNN`, `<Title>` and the `Feature:` line (it must equal the directory name).
- Status: always `Draft`. Never write `Approved`; only the human approves. When the
  human explicitly approves in chat, record it as
  `- Approved by <name>, YYYY-MM-DD: <the human's words>` and set the status to
  `Approved (YYYY-MM-DD, <name>)` with the same name and date.
- Use facts from the conversation, the roadmap and the code. Ask about anything
  missing instead of inventing it. A placeholder `<...>` may stay in a Draft.
- Traceability: `REQ-n` in the spec, `AC-n (REQ-n)` for criteria, plan rows name
  their requirements, tasks are `- [ ] T-n (REQ-n, AC-n): ...` and use only IDs
  that exist in `spec.md`.

## 6. Finish

- Report the file path and its status.
- Run `uv run --locked pytest tests/framework/test_spec_templates.py -q` and report
  the real result.
- Name the next human approval point: `spec` -> H1 (approve the spec), `plan` ->
  H2 (approve the plan and any ADRs), `tasks` -> part of H2.
- Never commit, push or open a pull request from this skill.
