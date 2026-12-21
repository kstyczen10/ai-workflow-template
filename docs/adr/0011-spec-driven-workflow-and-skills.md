# ADR-0011: Spec-Driven workflow and project skills

- Status: Accepted
- Date: 2026-12-21
- Related: M5, FR-01, FR-04

## Context

The template needs a repeatable path from an idea to a reviewed pull request
(FR-01) and at least three skills that support it (FR-04). Agents lose chat
history between sessions, so the state of a feature must live in files. Claude
Code skills are prompt files in `.claude/skills/<name>/SKILL.md`. Their frontmatter
can pre-approve tools (`allowed-tools`), add hooks, and run shell commands while
the skill loads (`` !`command` ``). Injected commands run without a permission
prompt and without PreToolUse hooks, and `allowed-tools` of a project skill applies
even in `-p` runs in an untrusted folder (official skills documentation, read
2026-12-21). The M3 rules and the M4 hooks must keep applying to everything a skill
does.

## Decision

- One directory per feature, `specs/NNN-short-name/`, with `spec.md`, `plan.md` and
  `tasks.md` created in that order from `specs/_template/`. Statuses and
  traceability IDs (`REQ-n`, `AC-n`, `T-n`) are defined in `specs/README.md` and
  checked by tests, which accept valid partially completed features.
- Only the human approves a spec, plan or ADR. Approved documents are not changed
  without explicit permission.
- Three manual-only skills: `write-spec`, `write-adr`, `prepare-pr`
  (`disable-model-invocation: true`). They link to the single copy of each
  template, write only after plan mode has ended, and never commit, push, open or
  merge pull requests.
- Skills use no `allowed-tools`, `hooks`, `model`, `context`, `agent` or `shell`
  fields and no shell injection. The project sets `disableSkillShellExecution: true`
  as a second layer.
- Recommended permission modes: `plan` for specification and design, `acceptEdits`
  for implementing an approved plan. The project still sets no `defaultMode`.
  Because `acceptEdits` auto-approves `rm` and `rmdir` inside the project, the ask
  rules `Bash(rm *)` and `Bash(rmdir *)` are added; ask rules are not
  auto-approved by any mode. The M3 rules are otherwise unchanged.

## Alternatives considered

- **Skills invocable by the model**: more convenient, but a skill could start
  without the human asking, and every description costs context in every session.
- **`allowed-tools` for the commands each skill runs**: fewer prompts, but the grant
  also applies in untrusted `-p` runs and widens the M3 policy per skill.
- **Dynamic context injection** (for example `` !`git status` `` in `prepare-pr`):
  bypasses prompts and PreToolUse hooks.
- **Templates copied into each skill directory**: two copies drift apart.
- **`defaultMode: acceptEdits` in project settings**: overrides each user's choice;
  ADR-0009 keeps the mode a personal decision.
- **Additional read-only allow rules for `gh`/`git` queries**: fewer prompts, but
  not approved for M5 (decision D3a).

## Consequences

- A new session resumes a feature from `tasks.md`, not from chat history.
- Skill output depends on the model; tests cover the format, safety rules and
  wiring of the skills and the structure of specs, and skill behaviour is checked
  manually.
- `disableSkillShellExecution` in project settings can be overridden by a user's
  local settings and does not affect bundled or managed skills; only managed
  settings enforce it. The skill tests remain the main control for project skills.
- In `acceptEdits`, `rm` and `rmdir` now prompt (verified live). The documentation
  lists `mv`, `cp`, `sed`, `mkdir` and `touch` on project paths as auto-approved;
  in the M5 live check on Windows `mv` still required approval.
