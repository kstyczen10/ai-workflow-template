# Milestone Report: M8 Docker

## 1. Summary

| Field | Value |
|---|---|
| Milestone | M8 Docker |
| Date | 2026-12-23 |
| Status | Complete; merged by the human on 2026-12-24 (pull request #11, squash `3c4098b`) |
| Branch | `feat/docker` (merged) |
| Reviewer | Three subagents (two rounds); independent review recorded on pull request [#11](https://github.com/kstyczen10/ai-workflow-template/pull/11) (no blocking findings); merged by the human |

`releasenote` now has a small Linux container image. It runs as a non-root user, adds only the
installed package to a pinned Python base image, and gives the same bytes and exit codes as the
command outside the container. A new CI job builds and tests it for `linux/amd64`. Docker was
not installed locally and the image is not published.

## 2. Objectives and scope

- Objective: a tested, reproducible container build ([Spec 003](../../specs/003-docker-image/spec.md), FR-07, NFR-03).
- In scope: `Dockerfile`, build-context allowlist, hashed build packages, container tests, one CI job, one Dependabot entry, user documentation, measurements on Linux.
- Out of scope: publishing or signing the image, other architectures, Compose, a vulnerability scanner, changes to the application, M9.

## 3. Completed tasks

- [x] T-1 to T-14 of [Spec 003](../../specs/003-docker-image/tasks.md).
- [x] Clarifications of H1 and H2: context allowlist, tools of the base image kept apart from added tools, proof of out-of-memory stops, marked Windows commands, temporary negative-control images, explicit platform, recorded measurements.

## 4. Files

| Change | Path | Purpose |
|---|---|---|
| Created | `Dockerfile`, `.dockerignore`, `docker/build-constraints.txt` | Image, allowlist, build packages with hashes |
| Created | `tests/container/` | Container tests, only with `RELEASENOTE_IMAGE` |
| Created | `tests/test_docker_files.py` | Static checks on every platform |
| Created | `docs/docker.md` | User documentation |
| Created | `docs/adr/0015-container-image-policy.md`, `specs/003-docker-image/` | Decisions, spec, plan, tasks |
| Created | `docs/reports/M8-docker.md`, `docs/reports/M8-reviews/` | This report and the review reports |
| Modified | `.github/workflows/ci.yml`, `.github/dependabot.yml` | Added lines only: job `docker`, ecosystem `docker` |
| Modified | `tests/framework/test_agents.py` | Checks the stored M8 review reports |
| Modified | `README.md`, `docs/architecture.md`, `docs/quality-gates.md`, `docs/releasenote.md`, `docs/requirements.md`, `docs/roadmap.md`, `docs/reports/LATEST.md` | Links, layout, new job, FR-07, status |
| Modified | `docs/reports/M7-demo-application.md`, `specs/002-changelog-cli/tasks.md` | Record of the M7 merge |

Unchanged [Verified with `git diff main`]: `src/`, `scripts/`, `.claude/`, `pyproject.toml`, `uv.lock`,
`.pre-commit-config.yaml`, `AGENTS.md`, `CLAUDE.md`.

## 5. Decisions

| Decision | Rationale | Alternatives | Record |
|---|---|---|---|
| Image policy (base, pinning, contents, user, updates) | Small, reproducible, few rights | Alpine, virtual environment, Docker actions | [ADR-0015](../adr/0015-container-image-policy.md) |
| 1 GiB without swap | Highest Linux peak 773 MiB, 24.5% free; P-5 asks for at least 20% | Higher limit | Plan, P-5 |
| 256 MiB for the out-of-memory test | Far below the peak (P-4) | None needed | Plan, P-4 |
| `tests/container/` is a package | A second top-level `conftest.py` would replace the one in `tests/framework/` when both are run together | Other file names | This report |
| The CI job installs the project after the image build | The project's own build backend is not pinned by hash and cannot influence the image this way | A separate job | This report |

## 6. Commands executed

| Command | Result | Status |
|---|---|---|
| `git push origin feat/docker` | Five pushes with implementation or tests, then the documentation | [Verified] |
| `gh pr create --draft` | Pull request #11 | [Verified] |
| `docker build --check` in CI | "Check complete, no warnings found." | [Verified] |
| `docker build --platform linux/amd64` in CI | Image built from the pinned inputs | [Verified] |

No Docker command was run locally.

## 7. Tests and quality checks

Final implementation run: [51218057282](https://github.com/kstyczen10/ai-workflow-template/actions/runs/51218057282)
at `70f3a9c`. Results of later commits are in the pull request.

| Check | Environment | Result | Status |
|---|---|---|---|
| All CI jobs | GitHub Actions | 7 of 7 passed | [Verified] |
| Container tests | `ubuntu-26.04`, Docker 29.4.2, Buildx 0.39.1, `linux/amd64` | 50 passed, none skipped | [Verified] |
| `pytest` | Ubuntu, Python 3.12 and 3.13 | 1307 passed, 5 skipped (4 Windows-only, 1 for the container tests); coverage 100% | [Verified] |
| `pytest` | Windows, Python 3.12 and 3.13 | 1305 passed, 7 skipped (6 Linux-only, 1 for the container tests); coverage 100% | [Verified] |
| All local gates of `AGENTS.md`, with the stored review reports | Windows, Python 3.12 and 3.13 | 1308 passed, 7 skipped; coverage 100%; Ruff, format, lockfile and pre-commit passed | [Verified] |

After the report was written [Verified]:

| CI run | Commit | Result |
|---|---|---|
| 51220476974 | `98098e8`, the reviewed head | 7 of 7 passed; 50 container tests, none skipped; Ubuntu 1310 passed, 5 skipped; Windows 1308 passed, 7 skipped; coverage 100%; 182 s |
| 51479681756 | `3c4098b` on `main` | 7 of 7 passed; 278 s |

### Measurements [Verified, CI]

| Size | Value |
|---|---|
| Image, compressed (`docker inspect` with the containerd store) | 43 129 983 bytes (43.1 MB) |
| Base image, compressed | 43 125 579 bytes (43.1 MB) |
| Image, unpacked files | 114 821 242 bytes (114.8 MB) |
| Files added to the base image | 33 577 bytes |

Each input ran with 1 GiB and no swap. The peak is `memory.peak` of the container; it includes
a small measuring process. Times are from the five runs on shared machines, so they vary.

| Input | Bytes | Peak | Command time |
|---|---|---|---|
| Two million short footers | 10 485 759 | 773 MiB | 3.9 to 6.7 s |
| Long breaking footers | 10 485 748 | 270 MiB | 2.0 to 3.4 s |
| One description of `<` | 10 485 760 | 175 MiB | 1.7 to 3.3 s |
| Digits only | 10 485 760 | 75 MiB | 0.4 to 0.7 s |
| 100 000 messages | 10 400 000 | 101 MiB | 0.8 to 1.5 s |

Starting the container added 0.3 to 0.8 s. The Linux peak is close to the 752 MiB measured on
Windows in M7.

| CI run | Commit | Docker job | Whole run | Result |
|---|---|---|---|---|
| 51213998985 | `28d94a0` | 86 s | 94 s | Docker job failed (see section 9) |
| 51214523402 | `4311de8` | 67 s | 103 s | passed |
| 51216038744 | `67627ae` | 103 s | 121 s | Docker job failed (see section 9) |
| 51216465417 | `40a722a` | 98 s | 219 s (the Windows jobs waited about 100 s for a machine) | passed |
| 51218057282 | `70f3a9c` | 102 s | 154 s | passed |
| 51219003164 | `d42e1df` | 103 s | 491 s (the Windows jobs waited about 405 s for a machine) | passed |

The last run took longer than the 5 minutes of NFR-07, only because of the wait for Windows machines. No
job ran longer than 2 minutes, and the Docker job does not delay the others.

### Out of memory [Verified, CI]

| Input | Limit | `OOMKilled` | Exit code | stdout |
|---|---|---|---|---|
| Two million short footers | 256 MiB | true | 137 | empty |
| Small | 256 MiB | false | 0 | correct |
| Two million short footers | 1 GiB | false | 0 | present |

### Contents of the image [Verified, CI]

- **Python base image, unchanged:** Python 3.13.18, pip 26.2.2 (its only Python package), 87 Debian packages; of the names checked, `sh`, `bash`, `apt`, `dpkg`, `perl`, `pip`, `idle` and `pydoc` are present, and `git`, `gcc`, `make`, `curl` and `wget` are not.
- **Added:** the seven modules, the package metadata and the empty directory `/work`.
- **Not present:** uv, Hatchling, pytest, Ruff, pre-commit.

### Negative controls [Verified, CI]

No incomplete Dockerfile was committed. Temporary images with one defect each were built and
removed. The checks reported every defect: no `USER`, no `-I`, an added program (as file, tool and
layer), an added module, a removed and a changed base file, and missing, changed or writable files of
the package. Without `.dockerignore`, the checks find all synthetic files in the context and the
unlisted module `extra.py` in the image. A build with a wrong hash or an unlisted
package fails and names the package.

### Reviews

| Round | Commit | code-reviewer | security-reviewer | qa-engineer |
|---|---|---|---|---|
| 1 | `4311de8` | 5 low, 1 info | 1 low, 2 info | 2 medium, 7 low, 2 info |
| 2 | `40a722a` and the draft of this report | 2 low, 1 info | 1 info | 5 low, 3 info |

No round had a blocking finding, and every packet was complete. All findings were fixed except one accepted
information item: outside the Docker build, Hatchling has only a lower bound (since M1). The image is now
built first, so this cannot affect it. Round 2 repeated all three reviews after the changes of round 1.
Its findings were about tests and documents and were fixed in `70f3a9c`. The Dockerfile, the workflow
and the application did not change after round 2, so no third round was run; all gates and CI were
repeated. The code reviewer's report was returned a second time, because its line of counts was not in
the required order. The reports of round 2 are in [M8-reviews/](M8-reviews/).

## 8. Security considerations

- The container tests run without network, capabilities, new privileges and a writable root file system, as in the documented commands. A test reads the active restrictions from inside the container.
- Images are pinned by digest and build packages by hash. A pinned image gets no fixes until an update is merged.
- The CI job has `contents: read`, no secret, no registry login and no new action.
- The context allowlist names single files. Synthetic `.env` and key files did not reach the context.
- pip, `apt` and a shell stay in the image as part of the base. No vulnerability scanner runs (Q-8).
- No credentials were used; marker files are synthetic. Permissions, hooks and approval rules are unchanged.

## 9. Errors and fixes

| Error | Cause | Fix |
|---|---|---|
| First CI run: 3 of 42 container tests failed | Mistakes in the tests: empty argument list; version in the golden heading; `User` missing in the configuration without `USER` | Tests corrected; the image was not changed |
| Third run: 2 new tests failed | The Dockerfile was not named, so the build stopped before the package check | `--file` added; the check of the error message had exposed it |
| `docker inspect` size was close to the download size | The runner's image store reports compressed sizes | Unpacked size recorded too |
| Plan named `ubuntu-24.04` and Docker 28.0.4 | Taken from documentation; the job got `ubuntu-26.04` and Docker 29.4.2 | Plan corrected with a note |
| Windows example broke for folder names with spaces or `&` | Path not quoted inside `cmd` | Quoted. The quoting was checked locally with a harmless argument printer instead of Docker |

## 10. Deviations from the specification

- None in behaviour. T-6 and the test strategy of the plan were changed by the human at H2 (negative-control images).
- AC-11 asks only for a comparison of the documentation with the tests; in addition, CI runs the two documented Linux commands.

## 11. Known limitations and technical debt

**NOT VERIFIED:**

- Every Docker command for Windows in [docker.md](../docker.md) (Docker Desktop was not installed).
- Architectures other than `linux/amd64`, other container programs, macOS.
- A Dependabot pull request for the base image. Its first run (51479690722, 2026-12-24) succeeded: it ignored uv as intended and found no newer base image [Verified].
- Documented but untested: `-t` with a pipe, `-v` with a missing file, a reader that ends early.

The new job is a required check since the merge [Verified: read from the branch protection on 2026-12-24].

Limitations:

- Images are not bit-identical; timestamps differ between builds.
- `ubuntu-latest` and its Docker version change without a commit.
- The total CI time depends on how long GitHub needs to provide machines (section 7).
- The largest input leaves about 250 MiB free under the 1 GiB limit. A test fails if less than 20% is free.
- uv, Hatchling and new minor versions of Python are updated by hand.

## 12. Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| Image builds in CI and `docker run <image> --help` exits 0 | Met | CI run 51218057282 |
| Runtime image runs as a non-root user | Met | `test_user`, control `no-user` |
| Image contains no development dependencies or secrets | Met | Content, tool, package and marker tests with controls |
| Spec 003: AC-1 to AC-8, AC-10, AC-11 | Met | Sections 7 and 8 |
| Spec 003: AC-9 | Met, except total time in one of six runs | One run took 491 s because of the wait for Windows machines |
| Spec 003: AC-12 | Met | Three reports in [M8-reviews/](M8-reviews/), ADR-0015 accepted, this report |

## 13. Git status

| Field | Value |
|---|---|
| Branch | `feat/docker` |
| Base | `main` at `05e32b4` |
| Commits in this milestone | `28d94a0`, `4311de8`, `67627ae`, `40a722a`, `70f3a9c`, `d42e1df`, `98098e8`; squashed as `3c4098b` |
| Working tree | clean at the merge; the merged tree is identical to `98098e8` |
| Pushed | yes; pull request [#11](https://github.com/kstyczen10/ai-workflow-template/pull/11), merged 2026-12-24T01:09:09Z by the human |

## 14. Recommended next steps

1. Check the first Dependabot pull request for the base image.
2. Plan M9 (requested on 2026-12-24).

## 15. Items requiring human approval

- [x] H3: pull request #11 ready for review (2026-12-24), "including the documented CI runner queue-time exception" (run 51219003164, 491 s).
- [x] H4: independent review and merge of the pull request (human, 2026-12-24).
