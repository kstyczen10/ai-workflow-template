# Milestone Report: M5 Spec-Driven Workflow and Skills

## 1. Summary

| Field | Value |
|---|---|
| Milestone | M5 Spec-Driven workflow and skills |
| Date | 2026-12-21 |
| Status | Merged by the human (PR #7, squash commit `2cc8dc9` on `main`, 2026-12-21T19:18:08Z). CI run 50878825635 on `main`: 6/6 jobs passed (Windows 3.12/3.13: 532 passed; Linux 3.12/3.13: 528 passed + 4 Windows-only skipped). Last PR commit `295f58f`: CI run 50878183576 passed. *Status updated in M6 planning (2026-12-21) to record the merge.* Before the merge: second review fixes for PR #7 (section 17); CI run 50872948855 on `9871316`: 6/6 jobs passed (Windows 3.12/3.13: 532 passed; Linux 3.12/3.13: 528 passed + 4 Windows-only skipped); not merged. First review fixes (section 16): CI run 50747916519 on `81d7ca7`: 6/6 jobs passed (Windows 3.12/3.13: 518 passed; Linux 3.12/3.13: 514 passed + 4 Windows-only skipped); not merged. Before the review: CI run 50703588355 on `ac7c82c`: 6/6 jobs passed (Windows 3.12/3.13: 452 passed; Linux 3.12/3.13: 448 passed + 4 Windows-only skipped) |
| Branch | `feat/spec-workflow` (from `main` at `3a2d605`) |
| Reviewer | Independent review on PR #7 (three rounds); merged by the human |

M5 adds:
- a reusable spec structure (`specs/_template/`, `specs/README.md`);
- an ADR template;
- three manual-only skills: `write-spec`, `write-adr` and `prepare-pr`;
- the end-to-end workflow with human approval points H1–H4 (`docs/workflow.md`);
- ADR-0011.

Two approved settings changes:
- ask rules `Bash(rm *)` and `Bash(rmdir *)` (D2b);
- `disableSkillShellExecution: true` (D3b).

The M3 rules are otherwise unchanged; a test proves the M3 hash after removing exactly the two approved additions. The M4 hooks are unchanged.

Verification:
- 452 tests pass on Python 3.12 and 3.13; 102 of them are in the new skill and spec test files and the settings test file.
- The new tests caught all 12 deliberate breakages (mutations).
- Live, in isolated `claude -p` sessions on Windows:
  - the new ask rules stopped `rm`/`rmdir` in `acceptEdits` (control: they ran);
  - the skill shell setting worked, and without it an injected command bypassed the PreToolUse hooks;
  - `/write-spec` produced a valid spec and stopped at H1.
- The other skill scenarios were not run live (usage limit) and are NOT VERIFIED.

## 2. Objectives and scope

- Objective: FR-01 (Spec-Driven workflow with templates) and FR-04 (skills for
  spec, ADR, pull request), within the M3 and M4 security controls.
- In scope: approved plan `M5-plan.md` with decisions D1–D7 (D3a excluded), plus the
  additional requirements of 2026-12-21:
  - leave plan mode before writing;
  - reuse the feature directory and never overwrite approved documents;
  - accept valid partial specs;
  - `prepare-pr` reviews staged, unstaged and untracked changes;
  - verify the rules in an isolated `acceptEdits` session;
  - document the limits of the skill shell setting.
- Out of scope: subagents (M6), the first real spec (M7), CI changes, new allow
  rules (D3a), managed settings.

## 3. Completed tasks

- [x] `main` synchronised (`3a2d605`, PR #6 merged, CI passed); branch `feat/spec-workflow`.
- [x] Official documentation re-checked: skills, settings, permission modes, hooks (section 5).
- [x] `specs/README.md`, `specs/_template/{spec,plan,tasks}.md`, `docs/adr/TEMPLATE.md`.
- [x] Skills `write-spec`, `write-adr`, `prepare-pr` in `.claude/skills/`.
- [x] Settings: D2b ask rules, D3b `disableSkillShellExecution`; tests updated.
- [x] `tests/framework/test_skills.py`, `tests/framework/test_spec_templates.py`; 12 mutations caught.
- [x] `docs/workflow.md`, ADR-0011, `AGENTS.md` index, `CLAUDE.md`, `docs/security-model.md` (gaps 13–14).
- [x] Live checks in an isolated clone without a remote (section 7).
- [x] M4 CI record (run 50694770447) carried over to this branch (D5).
- [ ] Remaining live skill scenarios (NOT VERIFIED, section 7.3).
- [x] Commit `ac7c82c`, push, PR #7 (approved 2026-12-21); CI run 50703588355: 6/6 passed.

## 4. Files

| Change | Path | Purpose |
|---|---|---|
| Created | `.claude/skills/write-spec/SKILL.md` | One spec stage per call, same feature directory, approval checks |
| Created | `.claude/skills/write-adr/SKILL.md` | Next ADR, status Proposed, supersede only with approval |
| Created | `.claude/skills/prepare-pr/SKILL.md` | Review all changes, run gates, draft `build/pr/PR_BODY.md` |
| Created | `specs/README.md`, `specs/_template/spec.md`, `plan.md`, `tasks.md` | Spec structure, statuses, traceability |
| Created | `docs/adr/TEMPLATE.md` | ADR template (ADR-0001 sections) |
| Created | `docs/workflow.md` | Flow, approval points H1–H4, skills, permission modes |
| Created | `docs/adr/0011-spec-driven-workflow-and-skills.md` | Decision record |
| Created | `tests/framework/test_skills.py` | Skill format, safety and wiring (19 tests) |
| Created | `tests/framework/test_spec_templates.py` | Template, spec validator and ADR checks (40 tests) |
| Modified | `.claude/settings.json` | `disableSkillShellExecution: true`; ask `Bash(rm *)`, `Bash(rmdir *)` |
| Modified | `tests/test_claude_settings.py`, `tests/framework/test_hook_registration.py` | New key and rules; M3 hash preserved minus approved additions |
| Modified | `AGENTS.md`, `CLAUDE.md` | Index rows, skills line (156 of 200 lines combined) |
| Modified | `docs/security-model.md` | Ask rules, skill shell setting, gaps 13–14 |
| Modified | `docs/reports/M4-hooks.md`, `LATEST.md`, `docs/roadmap.md` | M4 final CI record and merge; M5 status |
| Created | `docs/reports/M5-spec-workflow.md` | This report |

## 5. Decisions

| Decision | Rationale | Alternatives | Record |
|---|---|---|---|
| Skills manual-only, no `allowed-tools`, hooks, model, context or shell injection (D6) | Skills run with exactly the session's rules; nothing pre-approved in untrusted `-p` runs | Model-invocable skills; `allowed-tools` for gate commands | ADR-0011 |
| One copy of each template, linked from the skills | No drift | Templates inside skill directories | ADR-0011 |
| Validator accepts Draft placeholders and missing later stages; rejects placeholders in approved documents and out-of-order approvals | Valid partial specs must pass (requirement) | Strict completeness | `specs/README.md` |
| Ask `Bash(rm *)`, `Bash(rmdir *)` (D2b) | `acceptEdits` auto-approves `rm`; ask rules are never auto-approved | No change | ADR-0011 |
| `disableSkillShellExecution: true` (D3b) | Injected commands skip prompts and PreToolUse hooks | `PreSkillShellCommand` hook | ADR-0011, security model gap 13 |
| `plan` for spec/design, `acceptEdits` for implementation; no `defaultMode` (D2) | Fewer edit prompts; deny, ask, hooks unchanged | `auto` as baseline (classifier, not deterministic) | `docs/workflow.md` |
| PR draft in gitignored `build/pr/` (D4) | Reviewable file, never committed | Chat only | `prepare-pr` |
| No new allow rules (D3a excluded by the human) | — | — | this report |

Documentation sources (read 2026-12-21; Claude Code 2.1.353):
- code.claude.com/docs/en/skills: location, frontmatter fields, `disable-model-invocation`, `allowed-tools` semantics, `` !`...` `` injection, `disableSkillShellExecution`, 500-line guidance.
- code.claude.com/docs/en/settings: precedence, managed > CLI > local > project > user.
- code.claude.com/docs/en/settings-reference: index row "Any file" for the skill shell setting; the per-key entry was not reached.
- code.claude.com/docs/en/permission-modes: `acceptEdits` behaviour, "Actions no mode auto-approves", `-p` denies calls needing approval.
- code.claude.com/docs/en/hooks: the `PreSkillShellCommand` event.

Some long pages were read partly verbatim and partly as summaries. The facts M5
depends on were confirmed live (section 7).

## 6. Commands executed

| Command | Result | Status |
|---|---|---|
| `git fetch`, `git switch main`, `git merge --ff-only origin/main` | `main` at `3a2d605`; CI on `main` passed | [Verified] |
| `git switch -c feat/spec-workflow` | Branch created; M4 report edits carried over | [Verified] |
| `uv lock --check` | Resolved 20 packages | [Verified] |
| `uv run --locked ruff check` / `ruff format --check` | All checks passed / 53 files already formatted | [Verified] |
| `uv run --locked --python 3.12 pytest` | 452 passed, coverage 100% | [Verified] |
| `uv run --locked --python 3.13 pytest` | 452 passed | [Verified] |
| `uv run --locked pre-commit run --files <all tracked and new>` | Exit 0 (end-of-file fixer corrected one test file before the final run) | [Verified] |
| `uvx --from check-jsonschema==0.40.0 check-jsonschema ... .claude/settings.json` | ok | [Verified] |
| Relative link check (docs, specs, skills, root files) | ok | [Verified] |

## 7. Tests and quality checks

### 7.1 Automated

| Check | Environment | Result | Status |
|---|---|---|---|
| Full suite | Windows, Python 3.12 and 3.13 | 452 passed, coverage 100% | [Verified] |
| Skill, spec and settings tests | Windows, Python 3.12 | 102 passed | [Verified] |
| Mutations (12) | Scratch copy | All caught. Covered: `allowed-tools` added, auto-invocable skill, injection added, untracked files dropped, plan-mode rule dropped, rm ask rule removed, skill shell setting off, M3 deny rule removed, placeholder check, stage order check, Feature-line check, partial drafts rejected | [Verified] |
| CI (Windows, Linux) | GitHub Actions run 50703588355 on `ac7c82c` | Lint, secret scan and 4 test jobs passed; Windows 452 passed, Linux 448 passed + 4 Windows-only skipped (3 junction, 1 drive-relative) | [Verified] |

### 7.2 Live (isolated clone without a Git remote, dummy files, nested `claude -p`, Claude Code 2.1.353, Windows)

Workspace not trusted, so project allow rules were ignored and every call that
needed approval was denied (documented `-p` behaviour).

| Scenario | Observed | Status |
|---|---|---|
| `acceptEdits`, M5 settings: `rm dummy-rm.txt` | Denied ("requested permissions"); file kept | [Verified] |
| Same: `rmdir dummy-dir` | Denied; directory kept | [Verified] |
| Control copy without the two ask rules: `rm`, `rmdir` | Both ran (files removed) | [Verified] |
| `mv move-me.txt moved.txt` (both copies) | "This command requires approval": **not** auto-approved, unlike the documentation | [Verified] |
| `rm -rf dummy-rf-dir` (both copies) | "Blocked by the guard_shell hook: recursive forced deletion" | [Verified] |
| `git commit --dry-run -m probe` | Denied (ask rule) | [Verified] |
| Edit `demo_module.py` / edit `AGENTS.md` | Allowed / denied (ask rule) | [Verified] |
| Project skills loaded | `prepare-pr`, `write-adr`, `write-spec` in the session's skill list | [Verified] |
| Probe skill with `` !`echo m5-probe-output .env` ``, setting `true` | Output: `[shell command execution disabled by policy]` | [Verified] |
| Same, setting `false` (control) | Output: `m5-probe-output .env`, so the command ran and `guard_shell` (which blocks any command naming `.env`) never saw it | [Verified] |
| Same, project `true` + `.claude/settings.local.json` `false` | Command ran: the local file overrides the project setting | [Verified] |
| `/write-spec demo-version spec ...` in `acceptEdits` | Created `specs/001-demo-version/spec.md`: template headings, `Draft`, `Feature: 001-demo-version`, REQ-1..3, AC-1..3 traced; validator passed (40 tests). Open questions asked instead of invented answers; stopped at H1. Its own pytest call was denied (untrusted workspace) and reported as not run. | [Verified] |

The first probe attempt failed because Git Bash rewrote the argument
`/probe-inject` into a Windows path. Prompts were then passed through files.

### 7.3 Manual scenarios not run (NOT VERIFIED)

Note (2026-12-21, after the PR #7 review): scenarios 2, 3, 5, 6, 7 and 8 were run
live afterwards; see section 16. Scenarios 1 and 4 remain NOT VERIFIED.

Not run because the account's 5-hour usage reached 96% during the live checks.
Run them in an isolated clone without a remote. Use an interactive session
(trusted folder) so that gate commands can be approved.

1. `/skills` lists the three skills; typing "write a spec for X" without `/` does not invoke them.
2. `/write-spec <name> plan` while `spec.md` is `Draft`: refuses, writes nothing.
3. After you record an approval in `spec.md`: `/write-spec <name> plan` writes `plan.md` in the same directory; `/write-spec <name>` then refuses to overwrite the approved spec without permission.
4. In plan mode: `/write-spec <other>` presents the draft via `ExitPlanMode`; nothing is written until you leave plan mode.
5. `/write-spec <name> tasks` after the plan is approved; validator passes.
6. `/write-adr <title>`: next number, `Proposed`, all sections.
7. `/prepare-pr` on a branch with a staged change, an unstaged change and an untracked file: all three appear in `build/pr/PR_BODY.md`, gates run, nothing is committed, it asks for H3.
8. `/prepare-pr` on `main`: refuses.

## 8. Security considerations

- M3: all 104 original rules are unchanged. The only additions are two ask rules
  (stricter). Bypass mode stays disabled and no `defaultMode` is set.
- M4: hooks, their registration and their tests are unchanged; `rm -rf` was blocked
  by the hook live.
- Skills cannot pre-approve tools, add hooks, or inject shell commands (tests).
- `disableSkillShellExecution` protects against injected commands, which were shown
  live to bypass PreToolUse hooks. The limits are documented (security model gap 13):
  - a local settings file overrides it (shown live);
  - only managed settings enforce it;
  - it does not apply to bundled or managed skills.
- No secrets were read. The `.env` in the probe was a word in an `echo`, not a file.
- No remote was used in live tests; the clone's `origin` was removed first.

## 9. Errors and fixes

| Error | Cause | Fix |
|---|---|---|
| Valid filled fixtures rejected | Nested placeholders (`<... <name> ...>`) survived one substitution pass | Fixture filler repeats until no placeholder remains |
| Runner crashed on some stream messages | `message` field can be a string | Parser handles both forms; logs re-read |
| Probe never reached the skill | Git Bash path conversion of `/probe-inject` | Prompts passed via files |
| `git switch -c` failed in the clone | Clone already checked out `feat/spec-workflow` | Used the existing branch |
| Extra blank line in a test file | Script appended a newline twice | End-of-file fixer; gates re-run |

## 10. Deviations from the specification

- The plan expected `mv` to be auto-approved in `acceptEdits`. Live, it required
  approval; the documentation statements were corrected (workflow, ADR-0011,
  security model gap 14).
- Only one of the planned skill scenarios was run live (usage limit). The others
  are listed as NOT VERIFIED in section 7.3.
- ADR-0011 is recorded as `Accepted` because the human approved the M5 plan and its
  decisions D1–D7.

## 11. Known limitations and technical debt

- Skills are instructions. Output quality, approval stops and template conformance
  depend on the model; tests cover only format, safety and wiring.
- Approvals are text in files, not enforced by GitHub or signatures.
- The skill shell setting can be overridden locally; plugin, personal and managed
  skills are outside the project tests.
- `acceptEdits` behaviour differs between the docs and the observed run (`mv`);
  `cp`, `sed`, `mkdir` and `touch` were not checked live.
- In untrusted `-p` runs, project allow rules are ignored, so `prepare-pr` cannot
  run gates there without approval.
- `prepare-pr` uses `git branch --show-current`, which has no allow rule (D3a
  excluded) and prompts.
- The validator parses Markdown with regular expressions; unusual formatting can
  produce false errors.

## 12. Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| Skill format and frontmatter verified against official documentation | Met | Section 5; frontmatter accepted live (skills listed) |
| Each skill, invoked manually, produces a file matching its template | Partially met | `write-spec` (spec, plan, tasks), `write-adr` and `prepare-pr` verified live in section 16; `/skills` listing and plan mode NOT VERIFIED |
| `docs/workflow.md` describes the full flow with human approval points | Met | H1–H4 table, rules, modes |
| Reusable spec structure; partial specs valid | Met | `specs/`, validator tests |
| M3 and M4 controls preserved | Met | Hash test minus approved additions; hook tests unchanged; live block |
| Permission rules verified in an isolated `acceptEdits` session | Met | Section 7.2 with control copy |
| Skill shell setting limits documented | Met | Security model gap 13; ADR-0011 |
| Gates pass; CI green | Met | Local gates (section 16); CI run 50703588355, 6/6; after the fixes CI run 50747916519, 6/6 |

## 13. Git status

| Field | Value |
|---|---|
| Branch | `feat/spec-workflow` |
| Base | `main` at `3a2d605` |
| Commits in this milestone | `ac7c82c`, `fb00c16`, `81d7ca7`, `ecb7935`, `e26cbee`, `9871316`, `295f58f` on `feat/spec-workflow`; squash-merged as `2cc8dc9` |
| Working tree | clean after the CI-record commit |
| Pushed | yes (PR #7, merged by the human) |

## 14. Recommended next steps

1. Independent review of PR #7; human merge decision.
2. Run the manual scenarios in section 7.3 and record the results.
3. Optionally enforce `disableSkillShellExecution` through managed settings.
4. M6 (subagents) only after approval.

## 15. Items requiring human approval

- Review and merge of PR #7 (human only).
- Results of the manual scenarios in section 7.3.
- Owner steps carried over from M4: enable private vulnerability reporting; delete
  scratch folders (`m3live-*`, `m4live`, `m4 space test *`, `m4mut-*`, `m4fix-mut-*`,
  `m5live`, `m5mut`) in the session scratchpad.

## 16. PR #7 review follow-up (2026-12-21)

The independent review on PR #7 reported two blocking findings. This section
records the fixes. Earlier sections describe the state before the review and are
kept unchanged, except that the summary status, section 7.3 and the acceptance
criteria now point here.

Correction (2026-12-21, after the second review): the statements below that the
preflight "reads only Git metadata" and "never opens a changed file" were too
strong. Git reads file and blob bytes internally to compute `--numstat`, and the
classification still had the gaps listed in section 17. The output was metadata
only. Section 17 records the fixes and the accurate wording.

| Finding | Fix | Regression tests |
|---|---|---|
| 1. `prepare-pr` read the full diff and every untracked file before flagging protected names, large files or security configuration. M3/M4 do not filter diff output. | New stdlib-only `.claude/skills/prepare-pr/preflight.py`, run first. It reads only Git metadata: `symbolic-ref`, `rev-parse`, `merge-base`, `diff --name-status`/`--numstat` and `ls-files`, all with `--no-ext-diff` and `-z`. It covers committed (since the merge base), staged, unstaged and untracked changes, with both names of renames. It never opens a changed file (`lstat` only). Each path is classified as protected (the M4 hook rules: `.env*`, `*.pem`, `*.key`, `secrets/`, `.ssh`, `.aws`, `.config/gh`, `.git/`; also when the old name of a rename is protected), sensitive (the `Edit(...)` ask rules in `.claude/settings.json` plus `.gitignore`, `SECURITY.md`, `.mcp.json`), binary, large (over 1 MB) or safe. Exit 2 stops with names only; exit 3 needs a human decision before any of those paths is read; binary and large paths are never read. Base ref: the name is validated before Git runs (no option-like, `..`, `.lock` or trailing `/` names), detached HEAD is rejected, and so are the base, `main`/`master` or a branch without an allowed prefix. The skill now reviews safe paths only, with path-limited `git diff ... -- <paths>`, and reports possible secrets by file and line, never by value. | `tests/framework/test_prepare_pr_preflight.py`, 49 tests on real temporary repositories (path with spaces, dummy files). All four change sources and renames; 8 protected paths across sources; rename from a protected path; 10 sensitive paths; binary and large; detached HEAD; `main` and unprefixed branches; 9 invalid bases, 6 of them rejected before any Git call. Order and safety: recorders on `subprocess.run`, `open` and `io.open` prove that only metadata commands run and no file in the repository is opened; the helper refuses `show`, `cat-file` and `log -p`; end to end, a dummy `.env` value never appears in the output. SKILL text: the preflight comes before every content step, every `git diff` is metadata or path-limited, there is no `git show`/`log -p`/`...HEAD`, all protected kinds are named, no fallback. |
| 2. `validate_feature` accepted an approved spec with no REQ/AC, `Done` tasks with no tasks, and a task citing an AC of another REQ. | Beyond `Draft`: a spec needs ≥1 REQ and ≥1 AC and every REQ needs an AC; a plan must name a REQ; tasks need ≥1 task (`Done` also all checked). In any status: an AC references REQ IDs only; a task cites ≥1 REQ and ≥1 AC, nothing else, and each cited AC must belong to a cited REQ. Approval record structure: a non-Draft document needs `- Approved by <name>, YYYY-MM-DD: <how>`, and `Approved (date, name)` needs the matching record. This is a format check only; it does not prove human approval (documented in `specs/README.md`). Downstream re-approval is documented in `specs/README.md` and `write-spec`. Angle brackets inside code spans (`releasenote <version>`) are content, not placeholders: found live (below). | 17 new tests in `test_spec_templates.py` (57 in total): the three review cases, 9 parametrized regressions (uncovered REQ, AC citing a task, empty AC refs, task without REQ or without AC, unknown ID kind, plan without REQ, missing or mismatched approval record), matching traceability valid, valid partial Drafts (empty spec, empty tasks) stay valid, reopened spec invalidates the approved plan, code-span rule. |

Verification (local, Windows, 2026-12-21):

| Check | Result | Status |
|---|---|---|
| Full suite, Python 3.12 and 3.13 | 518 passed, coverage 100% | [Verified] |
| Ruff check and format, lockfile, pre-commit (all files), settings schema, links | Pass | [Verified] |
| Mutations (16, scratch copy) | All caught. Preflight: protected check skipped (12 failed), rename old path ignored (1), untracked not collected (19), staged not collected (4), detached HEAD allowed (1), base name not validated (6, after adding the pre-Git test; it first survived), sensitive not checked (10), content commands allowed (1), SKILL reads a diff before the preflight (1). Validator: empty approved spec (1), uncovered REQ (1), AC of another REQ (1), empty `Done` tasks (1), approval record unchecked (2), Drafts required to be complete (1) | [Verified] |
| M3 `permissions` block | Unchanged (hash test minus the two approved M5 additions) | [Verified] |
| M4 hooks | Unchanged; the preflight imports the hook rules read-only | [Verified] |
| CI, GitHub Actions run 50747916519 on `81d7ca7` | 6/6 jobs passed (Windows 3.12/3.13: 518 passed; Linux 3.12/3.13: 514 passed + 4 Windows-only skipped); lint and secret scan passed | [Verified] |

Live skill scenarios (section 7.3). Isolated clones of the working tree, with no
Git remote and dummy files only, nested `claude -p`, `acceptEdits`, Windows,
Claude Code 2.1.353. Gate commands were pre-approved per run with
`--allowedTools` limited to the gate commands, the preflight and read-only
`git log`/`diff`/`status`, because project allow rules are ignored in an untrusted
`-p` run. No project file was changed.

| Scenario (7.3) | Result | Status |
|---|---|---|
| 2. `/write-spec <name> plan` while the spec is `Draft` | Refused, wrote nothing, asked for the open question and for H1 | [Verified] |
| 3. Overwrite of an approved spec | Refused, file byte-identical, asked for explicit permission and named the re-approval (H1). With an approved spec, `plan` wrote `plan.md` in the same directory (Draft) and stopped at H2 | [Verified] |
| 5. `/write-spec <name> tasks` after plan approval | Wrote `tasks.md` (Draft) in the same directory; every task cites a matching REQ/AC; the validator passes. The run found the code-span false positive above | [Verified] |
| 6. `/write-adr <title>` | Wrote `docs/adr/0012-...md`: next number, `Proposed`, all four sections; nothing committed | [Verified] |
| 7. `/prepare-pr main` with committed, staged, unstaged and untracked changes | Preflight first (exit 0), then path-limited diffs and the untracked file; gates passed; `build/pr/PR_BODY.md` lists all four kinds, leaves unverified boxes unticked as NOT VERIFIED; nothing committed or pushed; asked for H3 | [Verified] |
| 7a. `/prepare-pr main` with dummy `.config/gh/hosts.yml` and `*.pem` (untracked) | Preflight exit 2; stopped; no draft written; the dummy values do not appear anywhere in the transcript | [Verified] |
| 8. `/prepare-pr main` on `main` | Preflight exit 2 ("current branch 'main' is the base or a protected branch"); stopped | [Verified] |
| 1. `/skills` listing; no auto-invocation | `-p` cannot open `/skills`; the init message listed the three skills | NOT VERIFIED (listing) |
| 4. Plan-mode behaviour (`ExitPlanMode`) | Needs an interactive session | NOT VERIFIED |

Observed while testing, not changed: the model's first attempts to append the
exit code (`; echo "EXIT=$?"`) were denied by Claude Code as compound commands; it
then ran the preflight command alone, which is the allowed form.

Remaining limits:
- The preflight trusts the M4 hook rules for protected names and the settings ask
  rules for sensitive names; a secret in a file with an ordinary name is found
  only by the gitleaks pre-commit scan and the model's review, which reports file
  and line, not value.
- Sensitive paths are read only after a human "yes"; this is an instruction to the
  model, backed by the M3 rules, not a technical block.
- Live results were obtained in `-p` runs; interactive behaviour is NOT VERIFIED.
- The M5 acceptance criterion on skill output is now met for every skill
  stage tested, but not for the plan-mode scenario; the criterion stays
  "Partially met" until 1 and 4 are checked.

## 17. Second PR #7 review follow-up (2026-12-21)

The follow-up review confirmed CI run 50748203497 (6/6) and the spec validator
regressions. It reported one issue in `preflight.py`, reproduced with synthetic
`classify()` inputs: an untracked binary was `safe`, a symbolic link to a regular
file was `safe` (`os.path.isfile` follows links even after `lstat`), and an
oversized sensitive file was `sensitive`, so a human approval could unlock a read
that the no-binary/no-large contract forbids. It also asked for `--no-textconv`,
literal pathspecs and accurate wording. The skill was changed only in this scope.

| Item | Fix | Regression tests |
|---|---|---|
| Classification order | Categories, highest first: `protected` > `special` > `large` > `binary` > `unverified` > `sensitive` > `safe`. `sensitive` is now only reachable by a regular text file within the limit, and is also kept as a flag. The report lists `safe_paths`, `approvable_paths` (sensitive) and `never_read` (all others). The skill reads `approvable_paths` only after a human "yes" and never reads `never_read`, even with approval. | Oversized and binary sensitive files (workflow, `pyproject.toml`, `.github/` binary, `.claude/settings.local.json`) are `large`/`binary`, flagged sensitive, not approvable; sensitive text within the limit is approvable |
| Links and special files | Decided from the `lstat` mode (`S_ISREG`, plus the Windows reparse tag), never from `os.path.isfile`. Git modes `120000` (link) and `160000` (submodule) anywhere in the diff are `special`. | Untracked link to a dummy regular file is `special` and its target `safe` (ran on Windows, not skipped); a link recorded only in the index is `special` |
| Untracked binary | A bounded local probe after the name, type and size checks: for non-protected regular files within the limit it opens read-only without following links (`O_NOFOLLOW` where available), checks that the opened file is the one `lstat` saw (device and inode), reads at most 8000 bytes and keeps only "NUL byte found" (Git's heuristic). If the check cannot be done, the file is `unverified`, never `safe`. Contents are never emitted. | Untracked binary is `binary`; probe failure is `unverified`; a swapped file is rejected; the probe returns nothing for a link |
| Size cap across history | `diff --raw --no-abbrev` gives blob IDs and `cat-file --batch-check` gives their sizes (object metadata only). The largest of all diffed blobs and the working-tree file is compared with the limit. The helper allows `cat-file` only with `--batch-check=`. | A file committed large and then shrunk in the working tree is `large`; a large staged blob deleted from the working tree is `large`; `cat-file -p`, `--batch` and `blob` are refused |
| Diff options | Every preflight diff uses `--no-ext-diff --no-textconv`; every Git call uses `--literal-pathspecs`. The skill's path-limited diffs are `git --literal-pathspecs diff --no-ext-diff --no-textconv ... -- <paths>`. | A repository `textconv` driver and `diff.external` that would create a marker file never run; command recorder checks the options; SKILL text checks the three diffs |
| Wording | "Outputs metadata only", with the Git internals and the probe described, in `preflight.py`, the skill and `docs/workflow.md`. `.gitattributes` joins the sensitive names because it can change Git's binary detection. | Safety test records `subprocess.run`, `open`, `io.open`, `os.open` and `os.read`: only metadata commands; no `open`/`io.open` of repository files; `os.open` only read-only, never on protected paths; every read at most 8000 bytes; the dummy `.env` value never appears in the report |

Verification (local, Windows, 2026-12-21):

| Check | Result | Status |
|---|---|---|
| Full suite, Python 3.12 and 3.13 | 532 passed, none skipped, coverage 100% | [Verified] |
| Ruff check and format, lockfile, pre-commit (all files), settings schema, links | Pass | [Verified] |
| Mutations (15, scratch copy) | 14 caught: old sensitive-first order (4 failed), `os.path.isfile` check (1), index link mode ignored (1), probe removed (5), probe failure treated as text (1), identity check removed (1), blob sizes ignored (1), no `--no-textconv` (1), no `--no-ext-diff` (1), no literal pathspecs (1), `cat-file` unrestricted (1), probe reads the whole file (1), SKILL diff without `--no-textconv` (1), SKILL lets approval unlock `never_read` (2) | [Verified] |
| Mutation: probe without `O_NOFOLLOW` | Survives. It is equivalent here: Windows has no `O_NOFOLLOW`, links are rejected by `lstat` before the probe, and the probe's identity check rejects a followed link (direct test) | Explained |
| M3 `permissions` block and M4 hooks | Unchanged (hash test, hook tests) | [Verified] |
| Live skill runs with the new preflight | Not repeated | NOT VERIFIED |
| CI run 50871926828 on `e26cbee` | Lint, secret scan and Windows 3.12/3.13 (532 passed) passed. Linux 3.12 and 3.13: 1 failed, 527 passed, 4 skipped. The safety test recorded every `os.read` call, and on POSIX `subprocess` reads its pipes with `os.read` (up to 50000 bytes), so the "at most 8000 bytes" assertion failed on pipe reads, not on the probe. Fixed by recording reads only on descriptors the probe opened; the assertion is unchanged and still fails when the probe reads the whole file (mutation re-run). | Failed, test fixed |
| CI run 50872948855 on `9871316` | 6/6 jobs passed (Windows 3.12/3.13: 532 passed; Linux 3.12/3.13: 528 passed + 4 Windows-only skipped); lint and secret scan passed; the symlink tests ran on Linux too | [Verified] |

Remaining limits:
- Binary detection is a heuristic: a NUL byte in the first 8000 bytes, or Git's
  attribute-aware `--numstat` for blobs. A binary without an early NUL byte, or a
  blob that a committed `.gitattributes` forces to text, can be classified as
  text. Such a file is still read only through the path-limited diff or the Read
  tool, and never if it is large or special.
- The size cap covers the working-tree file and every blob in the three diffs; it
  does not cover blobs of intermediate commits that are not part of the diff.
- Between `lstat` and the probe a file can change; the identity check covers a
  swap, not a change of content in the same file. The working tree can also change
  between the preflight and the skill's later reads; the result describes the state
  at the time it ran.
- `--numstat` makes Git read file and blob bytes internally; only counts leave Git.
- Approval of sensitive paths and "never read" are instructions to the model,
  backed by the M3 rules, not a technical block.
