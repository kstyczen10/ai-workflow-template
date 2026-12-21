# Specifications

Spec-Driven Development for this repository: `spec -> plan -> tasks -> implementation
-> review`. The full workflow, with the human approval points, is in
[docs/workflow.md](../docs/workflow.md). Templates are in [_template/](_template/).

## Layout

```text
specs/
  NNN-short-name/
    spec.md    # what and why: requirements and acceptance criteria
    plan.md    # how: approach, changes, decisions, test strategy
    tasks.md   # ordered checklist; the resume point for a new session
```

- `NNN` is a three-digit number, one higher than the highest existing feature
  directory. `short-name` is lowercase words joined by hyphens.
- One feature, one directory. Every stage of a feature lives in the same directory;
  the `Feature:` line in each file must equal the directory name.
- Stages are created in order. `plan.md` needs an approved `spec.md`; `tasks.md`
  needs an approved `plan.md`. A feature in progress may contain only `spec.md`, or
  `spec.md` and `plan.md`.

## Statuses

| File | Allowed statuses |
|---|---|
| `spec.md`, `plan.md` | `Draft`, `Approved (YYYY-MM-DD, <approver>)`, `Implemented`, `Superseded by <path>` |
| `tasks.md` | `Draft`, `Approved (YYYY-MM-DD, <approver>)`, `In progress`, `Done` |

- Only the human approves. The agent records an approval only after an explicit
  approval in chat, quoting it in the `Approval` section with the date.
- A document that is not `Draft` is not changed without the human's explicit
  permission. On permission its status goes back to `Draft` and the reason is
  added to the `Approval` section.
- A `Draft` may be incomplete: template placeholders (`<...>`), no requirements yet,
  no tasks yet and unchecked tasks are allowed. A document beyond `Draft` must not
  contain template placeholders (angle brackets inside a code span, such as
  `releasenote <version>`, are content) and must be complete:
  - `spec.md`: at least one `REQ-n` and one `AC-n`, and every requirement has an
    acceptance criterion;
  - `plan.md`: names the requirements it serves;
  - `tasks.md`: at least one task; `Done` only when every task is checked.
- A document beyond `Draft` has an approval record in its `Approval` section:
  `- Approved by <name>, YYYY-MM-DD: <how>`. For `Approved (YYYY-MM-DD, <name>)` the
  record must have the same name and date. This is a format check only; it does
  not prove that the human gave the approval.
- Re-approval flows downstream: when an approved spec goes back to `Draft`, an
  approved plan and tasks must go back to `Draft` too and be approved again (the
  validator rejects a non-Draft plan on a Draft spec, and non-Draft tasks on a
  Draft plan).

## Traceability

- Requirements `REQ-n` in `spec.md`; acceptance criteria `AC-n (REQ-n)`.
- Plan changes name the requirements they serve.
- Acceptance criteria reference requirements only: `AC-n (REQ-n[, REQ-m])`.
- Tasks `T-n (REQ-n, AC-n)`: at least one requirement and one criterion, every ID
  must exist in `spec.md`, and each cited criterion must belong to a cited
  requirement.
- Tests and the pull request name the spec directory and the IDs they cover.

The structure, statuses, stage order and IDs are checked by
`tests/framework/test_spec_templates.py` for the templates and for every
`specs/NNN-*/` directory.
