# Development workflow

Spec-Driven Development with Claude Code: `spec -> plan -> tasks -> implementation
-> review`. Decided in [ADR-0011](adr/0011-spec-driven-workflow-and-skills.md).
Spec layout and status rules: [specs/README.md](../specs/README.md).

## Flow and human approval points

| # | Step | How | Mode | Human gate |
|---|---|---|---|---|
| 1 | Start a fresh session; read `docs/reports/LATEST.md` and the roadmap | `/clear` or a new session | `plan` | — |
| 2 | Write the spec | `/write-spec <name>` -> `specs/NNN-name/spec.md` (Draft) | `plan`, then leave plan mode to write | **H1: approve the spec** |
| 3 | Write the plan; record decisions | `/write-spec <name> plan`; `/write-adr <title>` | `plan`, then leave plan mode to write | **H2: approve the plan and accept the ADRs** |
| 4 | Break the plan into tasks | `/write-spec <name> tasks` | `acceptEdits` | part of H2 |
| 5 | Create a branch and implement task by task; tick tasks; gates after each task | main session | `acceptEdits` | M3 ask rules prompt for agent configuration, dependencies, `rm`, commit, push |
| 6 | Review against the acceptance criteria | build the review packet, then ask `code-reviewer`, `security-reviewer`, `qa-engineer` explicitly ([agents.md](agents.md)); main session decides on findings | `acceptEdits` | approve sensitive paths for the packet (`--approve`) |
| 7 | Prepare the pull request | `/prepare-pr` -> `build/pr/PR_BODY.md` | `acceptEdits` | **H3: approve commit, push and pull request** |
| 8 | CI, independent review, fixes | GitHub Actions, reviewer | — | **H4: review and merge (human only)** |
| 9 | Milestone report (milestones only) | `docs/reports/`, `LATEST.md`, roadmap | `acceptEdits` | part of H3 and H4 |

Rules:

- Only the human approves. An approval covers the action it names (`AGENTS.md`);
  the agent records it in the `Approval` section of the spec file, quoting the
  human's words and the date.
- Skills write files only after plan mode has ended. In plan mode they present the
  draft with `ExitPlanMode`, and the human switches out of plan mode.
- All stages of a feature live in one `specs/NNN-name/` directory. A document that
  is not `Draft` is not changed without the human's explicit permission.
- `tasks.md` is the resume point: a new session continues from the first unchecked task.
- Skills never commit, push, open or merge pull requests.

## Skills

Project skills live in `.claude/skills/<name>/SKILL.md`. All three are manual-only
(`disable-model-invocation: true`): they run only when typed as `/name`, and their
descriptions do not use context until then.

| Skill | Purpose | Output | Template |
|---|---|---|---|
| `write-spec` | One stage of a feature spec | `specs/NNN-name/{spec,plan,tasks}.md` | `specs/_template/` |
| `write-adr` | A new ADR, status Proposed | `docs/adr/NNNN-title.md` | `docs/adr/TEMPLATE.md` |
| `prepare-pr` | Preflight with metadata-only output (`preflight.py`) first; then review safe committed, staged, unstaged and untracked changes; run gates; draft the PR body | `build/pr/PR_BODY.md` (gitignored) | `.github/pull_request_template.md` |

Security constraints for skills, enforced by `tests/framework/test_skills.py`:

- No `allowed-tools`: a skill gets exactly the permissions of the session. (A
  project skill's `allowed-tools` would apply even in a `-p` run in an untrusted
  folder.)
- No `hooks`, `model`, `context`, `agent` or `shell` fields.
- No dynamic shell injection (`` !`command` `` or ```` ```! ````): injected commands
  run before the model sees the skill, without a permission prompt and without
  PreToolUse hooks. The project also sets `disableSkillShellExecution: true`
  (limits in [security-model.md](security-model.md)).

## Permission modes

The project sets no `defaultMode` ([ADR-0009](adr/0009-claude-code-permission-policy.md)).
Choose the mode per session with Shift+Tab, `claude --permission-mode <mode>`, or in
your own `.claude/settings.local.json`.

| Mode | Use it for | What still applies |
|---|---|---|
| `plan` | Steps 1-3: reading, specs, plans, design | Read-only; leave it to write |
| `acceptEdits` (recommended for routine work) | Steps 4-9: implementing an approved plan | Deny rules, ask rules, protected paths, M4 hooks |
| `auto` (CLI default) | Acceptable personal choice | Deny and ask rules, hooks; a classifier decides the rest, which is not deterministic |
| `default` | Unfamiliar or sensitive work | Everything prompts except reads |
| `dontAsk` | CI only | Everything that would prompt is denied |
| `bypassPermissions` | Never (disabled by the project settings) | — |

In `acceptEdits`, file edits inside the project are approved without a prompt. The
documentation says the same for `mkdir`, `touch`, `mv`, `cp` and `sed` on project
paths; in the M5 live check (Windows, Claude Code 2.1.353) `mv` still required
approval. `rm` and `rmdir` prompt because of the M5 ask rules (verified), `rm -rf` and PowerShell deletions
stay denied or blocked, and edits to `.claude/**`, `.github/**`, `AGENTS.md`,
`CLAUDE.md`, `pyproject.toml`, `uv.lock` and `docs/security-model.md` still prompt.
Commits, pushes and pull request commands always prompt.
