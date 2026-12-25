# Milestone Report: M10 Release v1.0.0

**This is a progress report.** M10 is not complete, and nothing has been released.

## 1. Summary

| Field | Value |
|---|---|
| Milestone | M10 Release v1.0.0 |
| Date | 2026-12-25 |
| Status | Partial: pull request A merged, release preparation (B) pending review |
| Branch | `chore/release-preparation` |
| Reviewer | Independent review of pull request #13 (no blocking findings); B pending |

The plan for the release is approved. The time target of the local gate is decided, and the repository is prepared for a first release:
a description of the release procedure, a place for the changelog, prompts for release commands, and corrected status texts. The 14 manual
scenarios, the version change, the tag and the release are still to be done.

| Step | Content | State |
|---|---|---|
| A | NFR-07 decision ([ADR-0017](../adr/0017-local-gate-time-target.md)) | merged, pull request [#13](https://github.com/kstyczen10/ai-workflow-template/pull/13), `571ef39` |
| B | Release preparation: this change | pending review |
| - | Manual scenarios V-1 to V-14 | not started |
| C | Version 1.0.0, changelog, scenario results | not started |
| - | Tag, draft and published release | not started |
| D | Record of the release | not started |

## 2. Objectives and scope

- Objective: release v1.0.0 with checked criteria and a repeatable procedure.
- In scope of A and B: findings Q-1, Q-2 and Q-4 to Q-8 of the repository review, decisions D-1, D-2 and D-7.
- Out of scope of M10: new functions of `releasenote`, faster or parallel tests, release automation, publishing a package or an image.

## 3. Completed tasks

- [x] Merged state and CI of M9 and of pull request A checked.
- [x] Complete local gate measured five times; new target accepted (A).
- [x] Q-1: the adoption guide covers `CHANGELOG.md` and the release document; the files exist.
- [x] Q-2: refreshing the installed package after a version change is documented.
- [x] Q-4: M9 report, `LATEST.md` and roadmap describe the merged state.
- [x] Q-5: every `noqa` has a reason.
- [x] Q-6: [releasing.md](../releasing.md) describes the release procedure, including a publication date that changes after the merge
      (added at the owner's request).
- [x] Q-7: specs and plans 001 to 004 have the status `Implemented`.
- [x] Q-8: the `[VERIFY]` items of ADR-0004 and ADR-0005 are marked as settled.
- [x] D-7: `gh release` asks first, in both shells.
- [x] Median in ADR-0017 corrected (review of pull request #13).
- [ ] Q-3 (statements that there is no release), scenarios, version, changelog, tag, release.

## 4. Files (pull request B)

| Change | Path | Purpose |
|---|---|---|
| Created | `CHANGELOG.md` | Title and a note that there is no release yet; the 1.0.0 section follows in C |
| Created | `docs/releasing.md` | Release procedure |
| Created | `docs/reports/M10-release.md` | This report |
| Modified | `.claude/settings.json`, `docs/security-model.md`, ADR-0009 (note) | D-7 |
| Modified | `tests/test_claude_settings.py`, `tests/framework/test_hook_registration.py` | Expect the new rules; the hash of the M3 rules is unchanged |
| Modified | Adoption guide, `docs/quality-gates.md`, `README.md` | Q-1, Q-2, links to the new documents |
| Modified | ADR-0017, `docs/quality-gates.md`, `tests/test_adoption_docs.py` | Median 200 s instead of 201 s |
| Modified | Six test files | Reasons for `noqa`, comments only |
| Modified | `specs/001` to `specs/004` (`spec.md`, `plan.md`), ADR-0004, ADR-0005 (notes) | Q-7, Q-8 |
| Modified | M9 report, `LATEST.md`, `docs/roadmap.md` | Q-4, progress of M10 |

`src/`, `scripts/`, dependencies, CI, hooks, agents, skills and the earlier permission rules are unchanged.

## 5. Decisions

Decided by the owner on 2026-12-25 with the M10 plan:

| Decision | Content | Record |
|---|---|---|
| D-1 | Serial tests; target for the complete local gate below 5 minutes | ADR-0017 |
| D-2 | No `pytest-xdist` or `execnet`; faster tests in a future version | ADR-0017 |
| D-3 | Every `ACCEPTED LIMIT` needs the owner's individual approval and a reason | this report |
| D-4 | Independent adoption check (V-13) before the release | this report |
| D-5 | Changelog generated; only the version in the heading is changed by hand | [releasing.md](../releasing.md) |
| D-6 | The owner publishes the release | [releasing.md](../releasing.md) |
| D-7 | `ask` rules for `gh release *` | ADR-0009, note |
| D-8 | "Immutable releases" is switched on before publishing | [releasing.md](../releasing.md) |
| D-9 | Annotated, unsigned tag on the exact reviewed release commit, even if `main` advances | [releasing.md](../releasing.md) |
| D-10 | Four small pull requests | table in section 1 |

Made in B, for review: `CHANGELOG.md` already exists as a short placeholder, so that the adoption guide can name it and V-13 checks
the guide in its final form.

## 6. Commands executed

| Command | Result | Status |
|---|---|---|
| Every command of the table in `AGENTS.md`, five times in a row, clean clone of `208e64c` | 199.5, 199.8, 200.3, 206.4 and 201.2 s; all passed | [Verified] |
| Release rehearsal in a scratch clone: version 1.0.0, `releasenote` on the history, wheel | `uv sync --locked` alone kept version 0.1.0 and `test_smoke.py` failed; with `--reinstall-package` it passed. `releasenote` proposed 0.2.0 | [Verified] |
| Settings tests before and after the new rules | 3 failed as expected, then 63 passed | [Verified] |

## 7. Tests and quality checks

The complete local gate for pull request B, run on 2026-12-25 **one command after another** as ADR-0017 requires, on Windows with all files of the
change staged:

| Command of `AGENTS.md` | Time | Result | Status |
|---|---|---|---|
| `uv sync --locked` | < 0.1 s | passed | [Verified] |
| `ruff check`, `ruff format --check` | 0.1 s each | passed | [Verified] |
| `pytest`, Python 3.12.16 | 87.2 s | 1436 passed, 7 skipped; coverage gate passed | [Verified] |
| `pytest`, Python 3.13.17 | 94.2 s | 1436 passed, 7 skipped; coverage gate passed | [Verified] |
| `check_coverage.py` | 1.0 s | 100% lines, 100% branches (minimum 90% each) | [Verified] |
| `pre-commit run --all-files` | 6.4 s | passed, with the secret scan | [Verified] |
| `uv lock --check` | < 0.1 s | passed | [Verified] |
| **Complete gate** | **190.1 s** | passed; target below 5 minutes met | [Verified] |

After these results were written into this report, the same gate was run again in the same way before the commit; the pull request gives its result.

Earlier the same day the checks were run in parts at the same time. Then pre-commit once removed a trailing space in the M9 report. Also checked: the
schemas of the workflow and of the Claude Code settings (check-jsonschema 0.40.0), and the links of 92 Markdown files, none broken [Verified].

### CI

| Run | Commit | Result |
|---|---|---|
| [51711224708](https://github.com/kstyczen10/ai-workflow-template/actions/runs/51711224708) | `3e5db12`, reviewed head of A | 7 of 7 passed [Verified] |
| [51712427426](https://github.com/kstyczen10/ai-workflow-template/actions/runs/51712427426) | `571ef39` on `main` | 7 of 7 passed [Verified] |
| Pull request B | - | pending |

### Rehearsal of the changed adoption guide [Verified]

The changed guide was followed in two scratch copies on Windows, from step 1 to the commit in step 7, with the check of every step:

| Path | Demo | Docker | History | Tests in the full gate |
|---|---|---|---|---|
| A | replaced | dropped | deleted | 761 passed |
| C | renamed | dropped | kept | 1366 passed |

Both made one commit through the installed hook. The other paths were not repeated. This is a rehearsal by the agent that wrote the guide; it does
not replace the independent check V-13.

### Sources

code.claude.com/docs/en `permissions`, read on 2026-12-25: `Bash(gh release *)` also matches the bare command, PowerShell rules have the same
form, the order is deny, ask, allow, and an `ask` rule prompts in `auto` mode too. The page was read in part; it does not say how `ask` rules
behave in `acceptEdits` mode.

## 8. Security considerations

- The permission change is stricter. The new rules match command text; a script or `gh api` with other arguments is not covered by them
  (`gh api` has its own `ask` rule). They are not a sandbox.
- The hook `guard_shell.py` does not judge `git tag` or `gh release`. Only the `ask` rules and the owner's approval stand in front of them.
- That the new rules prompt in a live session is **NOT VERIFIED**.

## 9. Errors and fixes

| Error | Cause | Fix |
|---|---|---|
| Median of the gate reported as 201 s | Wrong value taken from the five runs | 200 s (200.3 s) in ADR-0017, `quality-gates.md` and the test; found by the independent review |
| Installed version stays old after a version change | uv does not see the change in `__init__.py` | `--reinstall-package`, documented |
| Guide test fails as soon as `CHANGELOG.md` names the project | The file was not in the guide | Step and table row added |

## 10. Deviations from the specification

- The plan listed parallel tests for A; the owner decided against them (D-1, D-2).

## 11. Known limitations and technical debt

- The commands for tag, draft and release are written from the command help and were not run.
- A tag can be deleted or moved by hand until "immutable releases" is on and the release is published.
- External links are not tested (Q-9, before the release).

## 12. Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| v1.0.0 criteria | Partially met | Criterion 3 now met (Q-5); 9 and 11 open |
| Scenarios V-1 to V-14 | Not met | all `NOT RUN` |
| NFR-07 decided | Met | ADR-0017 |
| Changelog generated by `releasenote` | Not met | pull request C |
| Tag after approval | Not met | - |

## 13. Git status

| Field | Value |
|---|---|
| Branch | `chore/release-preparation` |
| Base | `main` at `571ef39` |
| Commits in this milestone | `571ef39` (A, squash of `3e5db12`), then the commit with this report |
| Working tree | clean after the commit with this report |
| Pushed | with the pull request for B |

## 14. Recommended next steps

1. Independent review and merge of pull request B.
2. Manual scenarios, first in the terminal (V-1, V-2, V-7, V-8), then in scratch copies (V-3, V-4, V-5, V-14), then V-9 and V-13.
3. One decision per scenario that cannot be run (D-3), then pull request C.

## 15. Items requiring human approval

- [x] M10 plan with D-1 to D-10 (2026-12-25).
- [x] ADR-0017 and pull request A (2026-12-25).
- [x] Commit, push and pull request B, after a sequential gate (2026-12-25).
- [ ] Merge of pull request B (human only).
- [ ] Each `ACCEPTED LIMIT`, pull requests C and D, the tag, its push, the draft, and publishing.
