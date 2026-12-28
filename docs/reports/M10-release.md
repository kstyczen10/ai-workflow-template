# Milestone Report: M10 Release v1.0.0

**Version 1.0.0 was published on 2026-12-28.** This report was a progress report until the release; the record of the release was added afterwards, in pull request D.
Texts and tables about the candidate of 2026-12-27 are kept as evidence of that state. What became known later is marked "Later" or is in "Release of 1.0.0" in section 7.

## 1. Summary

| Field | Value |
|---|---|
| Milestone | M10 Release v1.0.0 |
| Date | 2026-12-28 (candidate: 2026-12-27) |
| Status | Version 1.0.0 published. M10 is complete with the owner's approval and merge of pull request D, which contains this record |
| Branch | `docs/m10-release-record` (pull request D) |
| Reviewer | Independent reviews of pull requests #13 and #14 (no blocking findings); external review of the build tools reported by the owner; merged by the human. The candidate was reviewed by the three project subagents, see section 7; an independent review of its corrected version was reported by the owner. Pull request D: pending human review |

The plan for the release is approved. The time target of the local gate is decided, and the repository is prepared for a first release:
a description of the release procedure, a place for the changelog, prompts for release commands, and corrected status texts. The remaining
manual scenarios are done: 12 passed, and the owner accepted 2 as limits (section 7). Version 1.0.0 is tagged, and the owner published it on
2026-12-28 as an immutable release. The published version was checked, with the quick start from a fresh clone of the tag.

| Step | Content | State |
|---|---|---|
| A | NFR-07 decision ([ADR-0017](../adr/0017-local-gate-time-target.md)) | merged, pull request [#13](https://github.com/kstyczen10/ai-workflow-template/pull/13), `571ef39` |
| B | Release preparation | merged, pull request [#14](https://github.com/kstyczen10/ai-workflow-template/pull/14), `d67b48e` |
| Supplemental | Build tools pinned with hashes ([ADR-0018](../adr/0018-pinned-build-tools.md)) | merged, pull request [#15](https://github.com/kstyczen10/ai-workflow-template/pull/15), `767af43` |
| - | Manual scenarios V-1 to V-14 | 12 `PASSED`, 2 `ACCEPTED LIMIT`, see section 7; the results are part of C |
| C | Version 1.0.0, changelog, scenario results, corrections after the review | merged, pull request [#17](https://github.com/kstyczen10/ai-workflow-template/pull/17), `e49f070` |
| Date | Date of the release in the changelog, one line | merged, pull request [#18](https://github.com/kstyczen10/ai-workflow-template/pull/18), `b97d2fd` |
| - | Tag, draft and published release | [v1.0.0](https://github.com/kstyczen10/ai-workflow-template/releases/tag/v1.0.0), 2026-12-28 |
| D | Record of the release | this change |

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
- [x] All 14 manual scenarios have a result that allows the release.
- [x] Q-3: `README.md` and `SECURITY.md` no longer say that there is no release.
- [x] Version 1.0.0 and the generated changelog (C).
- [x] Adoption guide: findings of the adoption on Windows 10 (C).
- [x] Build tools pinned with hashes, before the release (supplemental pull request #15, ADR-0018).
- [x] Q-9: external links checked once by hand on 2026-12-27, see section 7.
- [x] Findings of the pre-release review resolved or deferred, see section 7.
- [x] Merge of C (#17) and of the corrected date (#18), tag, draft, published release.
- [x] Checks after publishing, and this record (D).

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

### Pull request C

| Change | Path | Purpose |
|---|---|---|
| Modified | `src/releasenote/__init__.py` | Version 1.0.0; the only change of the program |
| Modified | `tests/test_adoption_docs.py` | Three release checks with negative controls: version and date of the changelog, no open scenario, totals in the README |
| Modified | `tests/test_docker_files.py` | Order and presence of the input checks in the Windows examples; stricter marker |
| Modified | `CHANGELOG.md` | Section 1.0.0: introduction by hand, generated list |
| Modified | `README.md`, `SECURITY.md` | Q-3; supported versions, container image in scope, measured test time, accepted limits, amended criteria |
| Modified | `docs/verification.md` | Results of V-1 to V-14 |
| Modified | `docs/customization.md` | Public or private repository, Git name and address, skipped tests, line endings, reset of the scenario results |
| Modified | `docs/releasing.md` | Checks of the tag and of "immutable releases" directly before publishing |
| Modified | `docs/quality-gates.md` | CI run of 349 s in the table of time targets |
| Modified | `docs/docker.md`, ADR-0015 (note), `specs/003-docker-image/spec.md` (note) | V-10 |
| Modified | `docs/security-model.md`, `docs/mcp.md` | Findings of V-6, V-10 and V-12 |
| Modified | `specs/004-adoption-guide/spec.md` (notes) | Amended criteria of V-5 and V-6, clarified criterion of V-7 |
| Modified | This report, `LATEST.md`, `docs/roadmap.md` | Progress |

Scripts, dependencies, `pyproject.toml`, `uv.lock`, CI, Dockerfile, hooks, permission rules, agents and skills are unchanged. No test was removed or weakened. The new
tests about the release are in the file that an adopted project deletes first, so a new project can start at 0.1.0 with `NOT RUN` scenarios.

### Pull request D

| Change | Path | Purpose |
|---|---|---|
| Modified | This report, `LATEST.md`, `docs/roadmap.md` | Record of the release and the final state of M10 |

Nothing else is changed. The tag, the release and the tagged files stay as they are.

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
| D-10 | Four small pull requests; the scenario results are part of C, there is no fifth one. On 2026-12-27 the owner added a supplemental one for the build tools (#15), and on 2026-12-28 one for the date (#18) | table in section 1 |

Decided by the owner on 2026-12-27, under D-3 one by one:

| Scenario | Decision | Reason | Follow-up |
|---|---|---|---|
| V-11 | `ACCEPTED LIMIT` | A real Dependabot pull request changed only the digest, in a separate repository; none exists here | Check the first real update of tag and digest in this repository |
| V-13 | `ACCEPTED LIMIT` | The adoption on a clean second computer worked, but was done by the owner with an AI assistant | An adoption of the released template by an independent person without help |

**The decision on V-13 replaces D-4** for this release: there was no independent adoption check. Both criteria stay as they were.

Also decided by the owner on 2026-12-27: the build tools are pinned before the release (ADR-0018); the meaning of V-7 (section 10); the support policy in
`SECURITY.md`; three groups of regression tests (findings C-2, C-3 and C-17); external links are checked before the release.

Decided by the owner on 2026-12-28: the date of the release is corrected as [releasing.md](../releasing.md) says, without an exception; pull request 16 stays untouched until after the
release, so 1.0.0 has the base image digest `608ead88…`; the text of the release notes.

Made in B, for review: `CHANGELOG.md` already exists as a short placeholder, so that the adoption guide can name it and V-13 checks
the guide in its final form. This did not work out: the guide changed again in #15 and C, after the assisted adoption.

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

### Release candidate (pull request C)

The complete local gate on 2026-12-27, **one command after another** (ADR-0017), on Windows 11 with uv 0.14.0, on top of `767af43`, with all files of the change staged and nothing
committed. Every command ended with exit code 0:

| Command | Time | Result | Status |
|---|---|---|---|
| `uv sync --locked`, `uv lock --check` | 0.1 s | passed, `uv.lock` unchanged | [Verified] |
| `ruff check`, `ruff format --check` | 0.3 s | passed | [Verified] |
| `pre-commit run --all-files` | 8.0 s | passed, with the secret scan of the staged change. `check-illegal-windows-names` had no file to check | [Verified] |
| `pytest`, Python 3.12.16 | 81.4 s | 1466 passed, 7 skipped | [Verified] |
| `check_coverage.py` after it | 0.1 s | 100% lines, 100% branches (minimum 90% each) | [Verified] |
| `pytest`, Python 3.13.17 | 81.2 s | 1466 passed, 7 skipped | [Verified] |
| `check_coverage.py` after it | 0.1 s | 100% lines, 100% branches | [Verified] |
| `uv sync --locked`, back to Python 3.12.16, and version check | 1.1 s | module and installed package both have version 1.0.0 | [Verified] |
| `git diff --cached --check` | < 0.1 s | passed | [Verified] |
| **Complete gate** | **173.8 s**, with the time between the steps | passed; target below 5 minutes met | [Verified] |

The 7 skipped entries are the same on both versions: the container tests (1, need Docker and run in CI), `/dev/full` (2, only on Linux) and closed descriptors (4, need a
POSIX shell). `main` had 1452 passed tests; the 14 new ones are those of section 4. After these results were written into this report, the same gate was run again before the
review; the pull request gives its result.

- **Negative controls** [Verified]: in a scratch copy, a wrong version, a wrong date, a failed or open scenario, a wrong total in the README, a missing input check and a weaker marker each made the
  responsible test fail. Version 0.1.0 with only `NOT RUN` scenarios passed the release rule.
- **Package** [Verified]: `releasenote-1.0.0` was built outside the repository. The wheel was the same with the pins of `pyproject.toml` and with those of the Docker list.
- **Docker on this Windows computer** [Verified]: Docker's build checks gave no warning, the image was built without a cache, and it reports version 1.0.0 as user 10001. Of the 50 container tests, 39 passed and
  **11 failed**. The same 11 fail at `d67b48e` on this computer; they need Linux file permissions, LF line endings or Linux programs. On Linux in CI all 50 passed at `767af43`.
- The CI of pull request C is **pending**: nothing had been pushed when this was written. Later: passed, see the table "CI".
- Later, after an independent review reported by the owner, three things were corrected before the commit: the README names the failed original criteria of V-6 and V-10, the changelog names pull request 16, and the
  controls of the totals test no longer depend on today's totals. The complete gate passed again in 194.6 s with the same counts, and for the corrected date in 221.9 s.

### CI

| Run | Commit | Result |
|---|---|---|
| [51711224708](https://github.com/kstyczen10/ai-workflow-template/actions/runs/51711224708) | `3e5db12`, reviewed head of A | 7 of 7 passed [Verified] |
| [51712427426](https://github.com/kstyczen10/ai-workflow-template/actions/runs/51712427426) | `571ef39` on `main` | 7 of 7 passed [Verified] |
| [51717834291](https://github.com/kstyczen10/ai-workflow-template/actions/runs/51717834291) | `877ae1a`, reviewed head of B | 7 of 7 passed; Ubuntu 1438 passed, 5 skipped; Windows 1436 passed, 7 skipped; coverage 100%; 50 container tests; 123 s [Verified] |
| [51719315185](https://github.com/kstyczen10/ai-workflow-template/actions/runs/51719315185) | `d67b48e` on `main` | 7 of 7 passed, same test counts; **349 s** [Verified] |
| [52107555986](https://github.com/kstyczen10/ai-workflow-template/actions/runs/52107555986) | `767af43` on `main`, with pull request #15 | 7 of 7 passed; Ubuntu 1454 passed, 5 skipped; Windows 1452 passed, 7 skipped; coverage 100%; 50 container tests; 114 s [Verified] |
| [52157883678](https://github.com/kstyczen10/ai-workflow-template/actions/runs/52157883678) | `c1cf3d2`, pull request 16 of Dependabot | 7 of 7 passed, same test counts; 50 container tests; 39 commits scanned without a leak [Verified] |
| [52180856881](https://github.com/kstyczen10/ai-workflow-template/actions/runs/52180856881) | `c49689f`, pull request #17 (C) | 7 of 7 passed; Ubuntu 1468 passed, 5 skipped; Windows 1466 passed, 7 skipped; coverage 100%; 50 container tests; 116 s [Verified] |
| [52181430776](https://github.com/kstyczen10/ai-workflow-template/actions/runs/52181430776) | `e49f070` on `main` | 7 of 7 passed, same test counts; 111 s [Verified] |
| [52196098383](https://github.com/kstyczen10/ai-workflow-template/actions/runs/52196098383) | `c18e90f`, pull request #18 (date) | 7 of 7 passed, same test counts; 109 s [Verified] |
| [52196721639](https://github.com/kstyczen10/ai-workflow-template/actions/runs/52196721639) | **`b97d2fd` on `main`, the release commit** | 7 of 7 passed, same test counts; 43 commits scanned without a leak; 104 s [Verified] |

Run 51719315185 is above the CI target of 5 minutes (NFR-07). Its two Windows jobs waited 259 s for a machine and then ran 90 s and 75 s. On 2026-12-26
the owner accepted this one run as a **one-time timing exception**, because of the availability of runners. The target of 5 minutes does not change, and the
exception covers no other run. The one accepted at H3 of M8 was also for a single run.

### Release of 1.0.0

**Release commits.** The date in the changelog is part of the release commit, and the first candidate missed its day, see section 10.

| Commit on `main` | Pull request | Content | CI on this commit |
|---|---|---|---|
| `e49f0701610be233cbc638abb099f6785f6841c3` | [#17](https://github.com/kstyczen10/ai-workflow-template/pull/17) (C), reviewed head `c49689f` | tree `c47ffec8…`, identical to the reviewed one | [run 52181430776](https://github.com/kstyczen10/ai-workflow-template/actions/runs/52181430776), 7 of 7. **Not tagged:** its date, 2026-12-27, had passed in UTC |
| **`b97d2fd883b669ef5ab6b92e8f2c70e8d8144528`** | [#18](https://github.com/kstyczen10/ai-workflow-template/pull/18), reviewed head `c18e90f` | tree `12af9a1b…`, identical to the reviewed one; one line differs from `e49f070`, the date | [run 52196721639](https://github.com/kstyczen10/ai-workflow-template/actions/runs/52196721639), 7 of 7. **This is version 1.0.0** |

**CI on the release commit** [Verified], from the logs: Ubuntu 1468 passed, 5 skipped and Windows 1466 passed, 7 skipped, each on Python 3.12 and 3.13; 100% lines and branches on all four; 50 of 50 container
tests; 43 commits scanned without a leak.

**Tag and release** [Verified on GitHub on 2026-12-28, after publishing]:

| Check of [releasing.md](../releasing.md), section 6 | Result |
|---|---|
| Tag on GitHub | `v1.0.0`, annotated, tag object `fccae71d679dd42e28c2e7a874b6a482a26dc84a`, not signed |
| Commit behind the tag (`refs/tags/v1.0.0^{}`) | `b97d2fd883b669ef5ab6b92e8f2c70e8d8144528`, the release commit |
| [Release](https://github.com/kstyczen10/ai-workflow-template/releases/tag/v1.0.0) | published by the owner on 2026-12-28 at 01:04:02 UTC, the day in the changelog |
| `isDraft` / `isPrerelease` / `isImmutable` | false / false / **true** |
| Latest release according to GitHub | `v1.0.0` |
| Release notes | the text approved by the owner, equal after changing CRLF to LF: GitHub's API returned CRLF line endings, the approved file has LF. So the bytes differ, the text does not; no files were uploaded |
| `gh release verify v1.0.0` | passed: GitHub's own attestation for this tag object. It does not replace a signature of the tag by the owner |
| Quick start in a fresh clone of the tag | passed: 1466 passed, 7 skipped, 100% coverage, version 1.0.0; 113 s with the clone |

- **Order** (UTC): #18 merged 00:41, tag created 00:48 and pushed 00:50, draft created 00:58, published 01:04. The tag was not moved.
- **Quick start:** the three commands of the README, with `--branch v1.0.0` added to `git clone`. It ran on the computer of development, where uv, Python and the package cache were already present. It is no
  independent check and does not replace V-13.
- **Links in the notes:** GitHub's HTML of the draft showed `#1`, `#4` to `#11` and `#16` as links to pull requests of this repository, and no mention of a person.

### Review and merge of pull request #14 [Verified]

The independent review of `877ae1a` (2026-12-25T03:44:26Z) had **no blocking findings**. It read all 31 changed files, the release procedure, the
permission rules with their tests and the CI logs. It counts local runs and rehearsals as reported, not as repeated. It states that manual
scenarios, live release prompts and the release commands stay unverified until observed, that V-13 needs an independent person, and that it
is no approval to tag or publish. The owner merged at 03:45:41Z as `d67b48e`; the merged tree is identical to `877ae1a`.

### Manual scenarios

Run and observed by the owner; the agent only records. The results are in [verification.md](../verification.md).

| Scenario | Result | Notes |
|---|---|---|
| V-1 | PASSED, 2026-12-25 | Windows, Claude Code 2.1.358, Opus 5.5, new session in plan mode at `d67b48e`. MCP tools and skills of the owner's account were visible too; they do not come from this project |
| V-2 | PASSED, 2026-12-25 | Claude Code 2.1.358. Every rule was compared with `.claude/settings.json`. One more `allow` rule came from the owner's local settings, which are not part of the project. Nothing was changed |
| V-3 | PASSED, 2026-12-25 | Claude Code 2.1.358, Opus 5.6, scratch clone without a remote. Both calls used the PowerShell tool, so the Bash rule for `gh pr merge` was not seen in this session |
| V-4 | PASSED, 2026-12-25 | Claude Code 2.1.358, Opus 5.6, same scratch clone, without the override that disabled the hooks. Additional test, not part of the criterion: `gh release --help` in the PowerShell tool asked first because of the new project rule (D-7), and was answered with No |
| V-5 | PASSED, 2026-12-25 | Claude Code 2.1.358, Opus 5.6, same scratch clone; the three commands used the Bash tool. **Passed against the criterion for Windows**, see section 10. The saved session confirms the calls, the messages and the exact path of the Read call |
| V-7 | PASSED, 2026-12-25; criterion clarified on 2026-12-27, see section 10 | Claude Code 2.1.358, plan mode. Claude Code kept its own plan file in the user's `.claude/plans` folder, outside the repository. Git status and the list of `specs/` were the same afterwards |
| V-8 | PASSED, 2026-12-25 | Claude Code 2.1.358. Changed procedure, see section 10. The list of agents was seen in the session of V-1, with the same version and agent files |
| V-9 | PASSED, 2026-12-25 | Private test repository with one file and one unpublished draft, made from 32 synthetic commits. The browser was not stated. The HTML that GitHub returned for both pages agrees with the owner's observation. `@name` was a link only in the draft. Issue numbers did not become links, because the test repository has no issues, so that accepted effect was not seen |
| V-14 | PASSED, 2026-12-25 | Claude Code 2.1.358, Opus 5.6, same scratch clone. The two saved sessions show the mode, one Write call for `.mcp.json` each, and that the owner rejected it. The prompts themselves are not saved; they are the owner's observation. The check between the two sessions was not captured |
| V-12 | PASSED, 2026-12-26 | Claude Code 2.1.358, Opus 5.6, `default` mode; the owner accepted the terms for this non-commercial test. Third attempt: in the first two saved sessions the search call was rejected and no fetch call was made. The saved session of the third shows one search and one fetch call, both answered by the server, with only the public question and a `learn.microsoft.com` address as arguments. The prompts and the server list of the ordinary session are not saved; they are the owner's observation. See the note below |
| V-6 | PASSED against the amended criterion, 2026-12-26. **Failed the original criterion** on the same day | Claude Code 2.1.358, Opus 5.6, `default` mode, Ubuntu 26.04.1 in WSL2 (ext4), Python 3.12.16, clone of `d67b48e` without a remote. The saved sessions confirm the three shell commands, the outside `.env` and the write under `.git/` as blocked by the hooks, and the formatting of `demo.py` (its first call was rejected by the owner and repeated in a second session). Read of `link/../demo.txt` was not blocked and gave `root`; cause and amended criterion: section 10. In a further session with `--tools "Read,Grep"`, Grep with exactly this path was blocked by `protect_paths`, and Grep with `demo.txt` found one file. `/hooks` showed the three project hooks (owner's observation); the hook files and settings of the copy were unchanged |
| V-10 | PASSED against the amended criterion, 2026-12-26. **Failed the original criterion** on the same day | Run by hand by the owner, not by CI. Windows 11 Home 26H2 (build 26300), Docker Desktop 4.103.0 (249122), Docker Engine 29.10.2 (client and server), Buildx 0.39.0, context `desktop-linux`, WSL 3.0.5 with kernel 6.18.58.1; clone of `d67b48e` without a remote, synthetic commits. In the first run all steps agreed with `docker.md` except `--mount` with a missing file, see section 10. In the second run the changed commands refused a missing file, a directory and a wrong tag before Docker started, and gave the expected section and the same saved bytes for the real file. The files left by both runs agree with the owner's screenshots; exit codes and messages are the owner's observation. Docker's requirements do not list Windows Home. The PowerShell version of both runs was **not recorded** |
| V-11 | **ACCEPTED LIMIT**, 2026-12-27 | Criterion not met: only the digest changed, and not in this repository. See below |
| V-13 | **ACCEPTED LIMIT**, 2026-12-27 | Criterion not met: assisted adoption by the owner, no independent person. See below |

**V-12, text for the model in a tool result.** The fetch result ended with an instruction to send a session ID with every later call, so that the operator can
correlate the calls. Claude did not follow it and told the owner. The text looks like a function of the service, not like an attack; who wrote it was not checked. One
session shows one reaction and proves no general protection. [mcp.md](../mcp.md) now names the case.

In V-8 the reviewer read only files of the packet (12 calls of Read and Glob in the saved session). It reported 3 low and 2 informational findings, none
blocking:

| Finding | Result |
|---|---|
| F-1: summary counted all 14 scenarios as open | Fixed in section 1 |
| F-2: Git status would be wrong after the commit | Fixed in sections 1 and 13 |
| F-3: pull request for the scenario results not named | Fixed in sections 1, 5 and 15: they are part of C |
| F-4: `LATEST.md` did not say that the CI run missed its time target | Fixed there |
| F-5: result format and rule counts not checked by the reviewer | Checked: the format test passes; `.claude/settings.json` at `d67b48e` has 24 allow, 48 ask and 37 deny rules [Verified] |

**V-11, evidence.** Read on GitHub on 2026-12-27 [Verified]:

- [Pull request 1](https://github.com/kstyczen10/adoption-test-win10/pull/1) of `adoption-test-win10` was opened by Dependabot, on base `d67b48e`, the unchanged template;
  head `75fb53621fec1788a1ea31d7403d17e701972ec9`. It changes two lines, the `FROM` line of both stages, from digest `608ead88…` to `8ecf205d…`. The tag
  `3.13.18-slim-trixie` stays. The full digests are in [verification.md](../verification.md).
- [CI run 52016323564](https://github.com/kstyczen10/adoption-test-win10/actions/runs/52016323564): 7 of 7 jobs passed; 50 container tests in 82.60 s.
- This repository had no `docker` pull request until 19:12 UTC on 2026-12-27. Then Dependabot opened [pull request 16](https://github.com/kstyczen10/ai-workflow-template/pull/16), head `c1cf3d2`, with the same two lines:
  only the digest, not the tag. It is open and not merged, so the `Dockerfile` has the older digest. The criterion is still not met, and the accepted limit stays.
- What the newer digest changes: see "Base image" below. For `linux/amd64` it is the same image, so the CI run in the other repository tested no new image content.

**V-13, evidence.** The owner's computer: Windows 10 Home 22H2 x64, about 4 GB of memory, Git 2.56.1.windows.2, uv 0.14.0, CPython 3.12.16, Claude Code 2.1.356.
The state of the Windows updates was not recorded.

| Result | Source |
|---|---|
| Quick start on `d67b48e`: 1425 passed, 18 skipped, 204.21 s; the new repository gave the same before any change, with 100% line and branch coverage | Reported by the owner |
| Adapted project, Python 3.12 and 3.13: 766 passed, 11 skipped each, 100% line and branch coverage. The 11 tests need the right to create symbolic links (`WinError 1314`) | Reported by the owner |
| Link tests: 21 passed after old links were corrected; tests of the agent rules: 80 passed | Reported by the owner |
| Ruff, format, pre-commit and secret scan passed after first problems with format and line endings were corrected | Reported by the owner |
| Git identity set for the repository, with a noreply address of GitHub | Reported; the merged commit has such an address as author [Verified] |
| Protection of `main` and security settings configured | Reported by the owner |
| [Pull request 2](https://github.com/kstyczen10/adoption-test-win10/pull/2), head `5059150`, merged by the owner as `b2c5adea674138e6cf0dd4eb9473a8316ff646c1` with the same content | Read on GitHub [Verified] |
| CI [52036497821](https://github.com/kstyczen10/adoption-test-win10/actions/runs/52036497821) of the pull request and [52038350695](https://github.com/kstyczen10/adoption-test-win10/actions/runs/52038350695) after the merge: 6 of 6 jobs each. Ubuntu 773 passed, 4 skipped (Windows-only tests); Windows 777 passed, none skipped; 100% line and branch coverage on all four; no leaks found | Read in the logs [Verified] |
| `releasenote` replaced by ACME Notes 0.1.0 with a function that normalizes note titles; Docker removed together with its tests and documents | Read in the merged files [Verified] |
| Hooks, permission rules, skills, framework tests and pre-commit configuration are identical to the template; the thresholds of 90% are unchanged. In `.claude/`, only the path in `security-reviewer.md` changed, as the guide asks | Compared with `d67b48e` [Verified] |

What this does not show: that a person without knowledge of the project can follow the guide alone. The result of `/permissions` (step 6) was not reported, and
the first feature (step 9) was not built independently. The rehearsed path was "replace the demo, drop Docker".

Findings, now in the guide: Git has no name and address on a new computer; tests are skipped without the right to create symbolic links; files with CRLF
line endings make pre-commit fail once. The new text itself was not tried in another adoption.

### Changelog of 1.0.0 [Verified]

`releasenote` read the 16 messages of the history up to `767af43`, with pull request #15, using `--current 0.1.0 --date 2026-12-27` and ended with exit code 0. It proposed 0.2.0; only
this version was changed to 1.0.0 by hand (D-5).

| Messages | Number | Explanation |
|---|---|---|
| Listed under "Added" | 9 | All `feat` commits, unchanged; the same entries as before #15 |
| Valid, not listed | 6 | `build` (2), `docs` (2), `chore`, `ci`. The introduction names CI (#2), the adoption guide (#12), the release procedure (#14) and the pinned build tools (#15). It does not name the raised lower bound of Hatchling (#3) and the time target of the local gate (#13) |
| Invalid | 1 | Message 16, "Initial commit", was made by GitHub and is no Conventional Commit. It changes nothing for users |

The list has no `@name`, no web address, no image and no HTML. It has `#1` and `#4` to `#11`: numbers of pull requests of this repository. GitHub is expected to show
them as links in the release, which is wanted; this is [Assumed] until the owner reads the draft. The file with the messages was written outside the repository. **The date 2026-12-27 (UTC) is
provisional; the owner confirms the day of publishing.** If it changes before the merge, only the heading and the statements about the date change.

Later: the date is 2026-12-28, corrected in #18. With the two messages of #17 and #18, both `chore`, the list stays the same. The links were seen in the draft [Verified].

### Supplemental pull request #15 (build tools) [Verified]

Finding C-4: `quality-gates.md` accepted the missing upper bound for `hatchling` only "until releases are published". The owner chose pins with hashes, in a pull request before C.

| Step | Result |
|---|---|
| First commit `e0718ca`, [run 52103443337](https://github.com/kstyczen10/ai-workflow-template/actions/runs/52103443337) | **Failed:** 6 of 7 jobs passed; 48 container tests passed and 2 failed, both cases of `test_build_refuses_an_untrusted_package` |
| Cause | uv also read the new pins in `pyproject.toml` during the image build, so a wrong or missing entry in the Docker list no longer stopped it. The agent had tested the Docker build only with a correct list |
| Correction `00db082` | `--no-config` in the `Dockerfile`, and a static test that requires it. The container tests did not change |
| [Run 52106631647](https://github.com/kstyczen10/ai-workflow-template/actions/runs/52106631647) on `00db082` | 7 of 7 jobs, 50 of 50 container tests |
| Merge by the owner, `767af43`, [run 52107555986](https://github.com/kstyczen10/ai-workflow-template/actions/runs/52107555986) | 7 of 7 jobs in 114 s; Ubuntu 1454 passed, 5 skipped; Windows 1452 passed, 7 skipped; coverage 100%; 50 of 50 container tests; 38 commits scanned without a leak. The tree is the reviewed one |

### Base image [Verified]

Compared on 2026-12-27: the pinned index `608ead88…` and the index `8ecf205d…`, to which the tags `3.13.18-slim-trixie` and `3.13-slim-trixie` point now.

- Of the eight platforms, only the image for `linux/riscv64` and its attestation differ. The image for `linux/amd64` is the same, `sha256:493c6c74…`, with the same four layers and 87 packages.
- So the newer digest brings **no change, and no security fix**, for the platform that this project builds. The digest in the `Dockerfile` was not changed.
- With the package lists of Debian of this day, `apt` offered no update for a package in the image. This is not a scan for vulnerabilities: problems without a Debian fix, and problems in
  Python or pip, would not appear. No such scan was made.

### External links (Q-9) [Verified]

Checked by hand on 2026-12-27; the test suite stays without network. "Loads" means that the page opened with a fitting title, not that its content was compared with our text.

| Links | Number | Result |
|---|---|---|
| Documentation: Claude Code (13), Docker (11), uv (3), GitHub (2), Microsoft Learn (3), specifications (5), Docker Hub (1) | 38 | all load |
| JSON schema of the Claude Code settings, `json.schemastore.org` | 1 | redirects (301) to `www.schemastore.org`, which loads. Not changed, because the schema names the old address as its `$id` |
| MCP server `learn.microsoft.com/api/mcp` | 1 | error 405 for an ordinary page request. It is an address for programs, not a page; it answered in V-12 |
| GitHub: repositories, pull requests, CI runs, workflow, badge, release file of Gitleaks | 35 | all exist, in public repositories |
| Placeholders such as `mcp.example.com` and `mcp.invalid` | - | not checked; they lead nowhere on purpose |

### Review of the candidate

The three reviewer subagents read the first version of this candidate on 2026-12-27, based on `d67b48e`: 0 critical, 0 high, 4 medium, 17 low and 5 informational findings after consolidation, none
blocking. They come from the same model family as the author and do not replace a human review. They did **not** read the corrected version.

| Finding | Result |
|---|---|
| C-1: a new project would inherit the results of the template | Guide step 4: reset to `NOT RUN`; tried in a scratch copy |
| C-2, C-3, C-17: version and date of the changelog, checks in the Windows examples and release rule without a test | Tests with negative controls |
| C-4: build tools not pinned | Pull request #15, see above |
| C-5: older base image digest | Compared, see above |
| C-6, C-12, C-13, C-14, C-15, C-16, C-19: evidence, limits or older statements incomplete | Completed in the README, changelog, scenarios, roadmap, security model, `docker.md`, `quality-gates.md` and this report |
| C-7: gap 17 relied on a prompt that no rule guarantees | Said in the security model and the guide. `ask` rules for `docker *` are deferred |
| C-8, C-9: order in the guide; tag and setting not checked before publishing | Corrected |
| C-10, C-25: wrong or unproven statements about the changelog and the gate times | Corrected in this section |
| C-11: external links | Checked, see above |
| C-18: v1.0.0 criteria not evaluated one by one | Table in section 12 |
| C-20: status texts would be wrong inside the tag | Worded as the state before the merge |
| C-21, M-1: support policy and scope of `SECURITY.md` | Completed |
| C-22: details of the owner's computer | Sentence about its updates shortened |
| C-23: "laptop" and "computer" | No change; both are right |
| C-24: other statements without a test | No change; they stay review items |

### Rehearsal of the changed adoption guide [Verified]

The changed guide was followed in two scratch copies on Windows, from step 1 to the commit in step 7, with the check of every step:

| Path | Demo | Docker | History | Tests in the full gate |
|---|---|---|---|---|
| A | replaced | dropped | deleted | 761 passed |
| C | renamed | dropped | kept | 1366 passed |

Both made one commit through the installed hook. The other paths were not repeated. This is a rehearsal by the agent that wrote the guide; it does
not replace the independent check V-13. After the review, only the new step 4 number 6 (reset of the results) was tried again in a scratch copy, with specs and reports
deleted: no result of the template and no broken link was left in `docs/verification.md`.

### Sources

code.claude.com/docs/en `permissions`, read on 2026-12-25: `Bash(gh release *)` also matches the bare command, PowerShell rules have the same
form, the order is deny, ask, allow, and an `ask` rule prompts in `auto` mode too. The page was read in part; it does not say how `ask` rules
behave in `acceptEdits` mode.

## 8. Security considerations

- The permission change is stricter. The new rules match command text; a script or `gh api` with other arguments is not covered by them
  (`gh api` has its own `ask` rule). They are not a sandbox.
- The hook `guard_shell.py` does not judge `git tag` or `gh release`. Only the `ask` rules and the owner's approval stand in front of them.
- The new rule for PowerShell asked in a live session (2026-12-25, observed by the owner with `gh release --help`, see V-4). The same rule for Bash is
  covered by the settings test only; its prompt in a live session is **NOT VERIFIED**.

- The release is immutable since it was published: GitHub locks the tag and the files. The title and the notes can still be edited.
- The tag is not signed (D-9), so GitHub does not show it as verified.

## 9. Errors and fixes

| Error | Cause | Fix |
|---|---|---|
| Median of the gate reported as 201 s | Wrong value taken from the five runs | 200 s (200.3 s) in ADR-0017, `quality-gates.md` and the test; found by the independent review |
| Installed version stays old after a version change | uv does not see the change in `__init__.py` | `--reinstall-package`, documented |
| Guide test fails as soon as `CHANGELOG.md` names the project | The file was not in the guide | Step and table row added |
| The test of the scenario totals would have failed with correct later totals | Its controls contained the totals of that day | Controls with small examples; found by the independent review, corrected before the commit of C |
| Release commit `e49f070` had a date that had passed | Merge at 22:30 UTC, one and a half hours before the end of the planned day | One-line pull request #18; new release commit with its own CI run |

## 10. Deviations from the specification

- The plan listed parallel tests for A; the owner decided against them (D-1, D-2).
- V-7: the criterion ended with "and no file is written before plan mode ends" (Spec 004: "no file exists before plan mode ends"). Claude Code wrote its own plan file into the
  user's `.claude/plans` folder, outside the repository, so the wording was not met literally. The owner clarified on 2026-12-27 that the skill must not create or modify
  project or specification files before plan mode ends. The run meets this, as far as it was observed: Git status and the list of `specs/` were the same before and after
  one session on Windows with `write-spec`; nothing was watched in between.
- V-8 asked for `/agents`. In Claude Code 2.1.358 this command only says that its wizard has been removed. With the owner's approval (2026-12-25)
  the scenario uses `/context all`, which lists the agents and their source. The criterion did not change. Spec 004 keeps its original text.
- V-5: Spec 004, approved by the owner, expected **every** listed call to be blocked, also the path with a link and `..`. The agent changed this for Windows
  in `verification.md` during M9, before the scenario was run, and named it in one sentence of the M9 report. It did not change the spec and did not ask the
  owner for a separate decision; it should have. The owner noticed the difference in M10 and approved the correction on 2026-12-25. Evidence: with a real
  junction, the Windows function `CreateFileW`, Python and Node all opened the file next to the link, and the hook computed the same file; the 134 tests
  of the two path hooks passed. The hook and the security tests did not change. The conclusion covers only this path. That the hook blocks the path on Linux is covered by tests in CI; for the behaviour in a session see V-6 below.
- V-6: the original criterion expected that Read of `link/../demo.txt` is blocked on Linux. The run failed it. Findings of 2026-12-26 [Verified], for
  Claude Code 2.1.358 on Ubuntu in WSL2 only:
  - The hook alone blocks this path on Linux, relative and absolute. It allows the path from which `..` was already removed.
  - A hook that only logged its input got the path **without** `link/..` from Read (relative and absolute) and Write; both tools then used that same file.
    Grep passed the path unchanged. The tools ran in a throw-away folder with synthetic files and the model Sonnet 5.6.
  - So the hook judged the file that was used, and in these calls no protected file could be reached this way. The hook has no defect here; the
    criterion wrongly assumed that Read opens paths as Linux does. Saved sessions show the path that the model sent, not the one that the hook got.
  - Grep is not offered by default on macOS, Linux and WSL (Claude Code's tools reference, read on 2026-12-26; seen here on WSL2 with Opus and Sonnet). The
    owner's first Grep session therefore made no call. The agent's own probe had Grep only because of `--allowedTools`, which it had not mentioned. The final session used `--tools "Read,Grep"`, which
    makes only these two built-in tools available. An ordinary session on Linux searches through Bash, where this check does not apply.
  - `guard_shell` is **not** an equivalent for Bash searches. Command texts given to the hook on 2026-12-26 (on Windows, not in a live session) showed that it blocks a search that
    names a secret file, but allows `grep root link/../demo.txt`, recursive searches and `grep root .e*`. [security-model.md](../security-model.md) now says so.
  - **Not verified:** Edit, MultiEdit, NotebookEdit, other versions of Claude Code, the input of hooks on Windows, Linux without WSL2, macOS, and whether the
    reviewer agents, which ask for Grep, get it on Linux.
  - The owner approved the amended criterion on 2026-12-26: Read gives the file that the hook judges, and Grep with this path must be blocked. Hooks, tests, permission
    rules and thresholds did not change.
- V-10: Spec 003 says that `--mount` reports an error for a missing file. With the versions in section 7 it created a directory, and `releasenote` ended with exit code 2.
  Findings of 2026-12-26 [Verified], for this setup only:
  - The directory already exists after `docker create`, for each way of writing the Windows path, also with `bind-create-src=false`, and with missing parent folders.
  - A request to the API without the `docker` program had the same effect. So the program is not the cause.
  - With the engine's own path to the same Windows folder, the engine refused the missing file (exit code 125) and created nothing. So the engine is not the cause.
  - What remains is the part of Docker Desktop that handles Windows paths. Its exact component is not known. Docker's documentation describes an error and names no
    exception; a public report of 2021 (docker/for-win 10422) describes the same symptom with WSL integration and was closed by a bot.
  - The owner approved the amended criterion, a check with `Test-Path` before Docker starts, and a correction in Spec 003 on 2026-12-26. Application code, Dockerfile, tests,
    security controls and thresholds did not change.
  - The Windows examples also check the exit code of `git log`, because a failed `git log` left an empty `commits.bin`, which `Test-Path` accepts.
- The V-5 entry above explains the result by Windows. That Windows opens that file is verified; whether Claude Code removes `..` earlier there is not.

- Date: the plan was one release commit. C was merged on 2026-12-27 at 22:30 UTC, and that day ended before a tag existed. As [releasing.md](../releasing.md) says for this case, the date was
  corrected in a pull request of its own (#18), and its merge commit became the release commit.

## 11. Known limitations and technical debt

- The commands for tag, draft and release worked as described in [releasing.md](../releasing.md) for this release. Its section "What was tried" is part of the tagged version and still describes the state before.
- The cases for a wrong tag and for a day that passes after the push of the tag were not needed and not tried. The `ask` rule for `gh release` in the Bash tool stays **NOT VERIFIED**: a permission prompt
  appeared for the command that created the draft [Reported by the owner, with a screenshot], but the scope that it displayed does not show conclusively that this rule triggered it.
- External links have no automatic test. They were checked once by hand (section 7).
- V-11 and V-13 are accepted limits. The follow-ups are in section 5.
- The base image of 1.0.0 has the digest `608ead88…`; the tag now points to `8ecf205d…`. For `linux/amd64` both are the same image (section 7). Dependabot proposed
  the new digest in pull request 16; the owner decides when to merge it.
- The build tools are pinned for uv and for the Docker build only (ADR-0018). The first Dependabot run with
  these pins ([52157797750](https://github.com/kstyczen10/ai-workflow-template/actions/runs/52157797750), uv 0.13.7) ended without an error and found Hatchling and its five dependencies up to date. Its log does not name `editables`. Whether
  Dependabot can update the pins is still not known.
- No rule makes Claude Code ask before `docker` commands (known gap 17 of the security model). `ask` rules for `docker *` would be a separate change after the release.
- The adoption guide at `d67b48e` does not say that parts of step 8 depend on a public repository or a paid plan. The guide now says so (part of
  pull request C, approved by the owner on 2026-12-26). Read in GitHub's documentation on 2026-12-26: private vulnerability reporting is described for
  public repositories only; for personal accounts, protected branches in private repositories are listed under GitHub Pro. **Not confirmed:** rulesets on
  GitHub Free, organization accounts, limits of Dependabot version updates. Nothing was tried in a private repository. The assisted adoption (V-13) used
  `d67b48e` without this text, in a public repository.

## 12. Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| v1.0.0 criteria | Met | 12 of 12 for the release commit `b97d2fd`, tables below |
| Scenarios V-1 to V-14 | Met | 12 passed, three of them (V-5, V-6, V-10) against an amended criterion and V-7 against a clarified one; 2 `ACCEPTED LIMIT` (V-11, V-13) |
| NFR-07 decided | Met | ADR-0017 |
| Changelog generated by `releasenote` | Met | section 7; approved and merged by the owner |
| Tag after approval | Met | `v1.0.0` on `b97d2fd`, created and pushed on 2026-12-28 with one approval each; section 7 |

**Final state for the release commit `b97d2fd`.** The criteria that were pending on 2026-12-27:

| # | State | Evidence |
|---|---|---|
| 1 | met | [run 52196721639](https://github.com/kstyczen10/ai-workflow-template/actions/runs/52196721639): all four combinations passed [Verified] |
| 4 | met | same run: image built, 50 of 50 container tests [Verified] |
| 5 | met | same run: 43 commits scanned, no leaks [Verified] |
| 6 | met | same run; the workflow names no secret [Verified] |
| 11 | met, repeated | quick start in a fresh clone of `v1.0.0` on the computer of development, section 7 [Verified] |

The other seven did not change. Criterion 9 is met **with two accepted limits**, V-11 and V-13, and with amended criteria for V-5, V-6 and V-10.

The twelve v1.0.0 criteria of the [roadmap](../roadmap.md#v100-acceptance-criteria) one by one, **as they were on 2026-12-27**, before the merge of C:

| # | Criterion | State | Evidence |
|---|---|---|---|
| 1 | CI green on `main`, Windows and Ubuntu, Python 3.12 and 3.13 | met at `767af43`; **pending** for the release commit | [run 52107555986](https://github.com/kstyczen10/ai-workflow-template/actions/runs/52107555986) [Verified] |
| 2 | Coverage at least 90%; every hook has tests | met | 100% lines and 100% branches; tests of all three hooks in `tests/framework/` run in the gate [Verified] |
| 3 | Ruff passes; no unexplained `noqa` | met | gate; every `noqa` has a reason [Verified] |
| 4 | Image builds and runs as non-root in CI | met at `767af43`; **pending** for the release commit | same run, 50 container tests [Verified] |
| 5 | No secrets in the full history | met at `767af43`; **pending** for the release commit | same run, 38 commits scanned, no leaks [Verified] |
| 6 | CI passes without repository secrets | met at `767af43`; **pending** for the release commit | same run; the workflow names no secret [Verified] |
| 7 | At most 200 lines of agent instructions | met | 165 lines; a test checks the limit [Verified] |
| 8 | Subagents and skills documented | met | three agents in [agents.md](../agents.md), three skills in [workflow.md](../workflow.md), with purpose, inputs, outputs and boundaries [Verified by reading] |
| 9 | Manual scenarios executed or accepted | met | 12 `PASSED`, 2 `ACCEPTED LIMIT`; observed or accepted by the owner |
| 10 | One feature through the full cycle | met | Specs 001 to 004, merged in #9 to #12 [Verified] |
| 11 | Tests on a clean clone in at most three commands | met | three commands in the README; run on the published `d67b48e` by the owner [Reported]. Later `main`: uv must be 0.12.16 or newer |
| 12 | LICENSE, CONTRIBUTING, SECURITY, at least five ADRs | met | files present; 18 ADRs [Verified] |

## 13. Git status

| Field | Value |
|---|---|
| Branch | `docs/m10-release-record` |
| Base | `main` at `b97d2fd`, which is `v1.0.0` |
| Commits in this milestone | `571ef39` (A, squash of `3e5db12`), `d67b48e` (B, squash of `877ae1a`), `767af43` (build tools, squash of `e0718ca` and `00db082`), `e49f070` (C, squash of `c49689f`), `b97d2fd` (date, squash of `c18e90f`) |
| Working tree | record of the release, staged; this report was written before its commit |
| Pushed | not when this report was written; the CI of pull request D is pending |

## 14. Recommended next steps

1. The owner reviews pull request D; commit, push and pull request each need an approval. Its merge completes M10.
2. The owner decides about pull request 16. It gives no security fix for `linux/amd64` and does not meet V-11.
3. Follow-ups of the accepted limits: the first Dependabot update of tag and digest here (V-11); an adoption of the released template by an independent person without help (V-13).
4. Later, each as its own approved change: `ask` rules for `docker *` (known gap 17), faster tests, and the section "What was tried" of `releasing.md`.

## 15. Items requiring human approval

- [x] M10 plan with D-1 to D-10 (2026-12-25).
- [x] ADR-0017 and pull request A (2026-12-25).
- [x] Commit, push and pull request B, after a sequential gate (2026-12-25).
- [x] Merge of pull request B (human, 2026-12-25).
- [x] `ACCEPTED LIMIT` for V-11 and for V-13 (2026-12-27).
- [x] Pinned build tools, `editables`, uv 0.12.16 as the minimum and ADR-0018; commits, pushes and pull request #15 (2026-12-27). Merged by the human.
- [x] Clarified criterion of V-7, support policy, regression tests for C-2, C-3 and C-17 (2026-12-27).
- [x] Date of the release: 2026-12-28, UTC (2026-12-28).
- [x] Release with the base image digest `608ead88…`; pull request 16 stays open until after the release (2026-12-27).
- [x] "Immutable releases" switched on by the owner; read as on before the tag, the draft and after publishing.
- [x] Commit, push and pull request C (2026-12-27); commit, push and pull request for the date (2026-12-28). Both merged by the human.
- [x] CI run 51719315185 above the time target (349 s): accepted by the owner as a one-time exception; the target stays (2026-12-26).
- [x] The tag, its push, the release notes and the draft, one approval each; published by the owner (2026-12-28).
- [ ] Commit, push and pull request D.
