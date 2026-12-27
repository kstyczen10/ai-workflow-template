# Spec 003: Docker image for releasenote

- Status: Implemented
- Feature: 003-docker-image
- Owner: Krystian Styczeń
- Related: M8 (roadmap), FR-07, NFR-02, NFR-03, NFR-07, ADR-0005, ADR-0007, ADR-0014, ADR-0015, Spec 002 (`specs/002-changelog-cli/`)

## Problem

`releasenote` needs Python and a clone of this repository. The template also promises a
container build in CI (FR-07, NFR-03), and none exists. A container adds its own risks: a
root user, files that do not belong in the image, exit codes that Docker itself uses, and a
memory limit that stops the program. `releasenote` was measured at up to 752 MiB for a
10 MiB input (Windows, M7).

## Goals

- One small image runs `releasenote` with the same output and exit codes as Spec 002.
- The build uses pinned inputs, and CI tests the finished image on every pull request.
- Users on Windows and Linux know which commands are safe for NUL-separated input.

## Non-goals

- Publishing the image to a registry, signing it, or attaching an SBOM.
- Windows containers, other architectures than `linux/amd64`, Compose, Kubernetes.
- A development container, or running agents in a container.
- Running `git` in the image, or any change to the code or behaviour of Specs 001 and 002.
- Bit-identical images. The base image, the build tools and the wheel are pinned; image
  timestamps are not.

## Requirements

- REQ-1: A `Dockerfile` in the repository root has a build stage that makes a wheel and a
  runtime stage that contains only the Python base image and the installed `releasenote`.
- REQ-2: Every external image is named by exact version tag and digest. Every package
  added for the build has an exact version and a hash. The uv version equals the one in
  CI. The Dockerfile needs no remote `# syntax=` frontend. The availability of every pinned
  version, digest and hash is verified before H2 and again by the build in CI.
- REQ-3: The runtime image has a fixed numeric non-root user, runs `releasenote` in exec
  form with Python's isolated mode, and works without network, capabilities or a writable
  root filesystem.
- REQ-4: `.dockerignore` excludes everything and then allows the files that the build needs,
  each by its full name. An unexpected file inside `src/releasenote/` is excluded too.
  Two groups of tools are kept apart:
  - *Part of the Python base image* (for example pip, `apt` and a shell): accepted,
    unchanged and documented.
  - *Added by this project for building or development* (uv, Hatchling and its dependencies,
    pytest, Ruff, pre-commit): never in the runtime image.

  The image also contains no test, document, `.git` data or secret, and no secret in build
  arguments, environment variables or the history.
- REQ-5: The container behaves like the command of Spec 002: options, file and stdin input,
  output bytes, diagnostics and exit codes 0, 2, 3 and 4.
- REQ-6: The same input, version and date give identical bytes in repeated runs, and the
  same bytes as `python -m releasenote` outside the container.
- REQ-7: Inputs at the limits of Spec 002 complete within a documented memory limit without
  swap. Peak memory and run time are measured on Linux and recorded. A container that
  exceeds a lower limit is really stopped by the kernel for lack of memory, and this never
  looks like a success.
- REQ-8: A new CI job on Ubuntu builds the image, runs Docker's build checks and tests the
  image on every pull request and on `main`. It uses `contents: read`, no secret and no
  registry login. The job fails if a container test is skipped.
- REQ-9: Existing jobs, thresholds, hooks, permissions and approval rules stay as they are.
  Dependabot also proposes updates of the base image.
- REQ-10: `docs/docker.md` explains building, stdin, files, saving output, exit codes, memory
  and updating the pinned versions, for Linux and Windows. Commands that were not run on
  their platform, above all local Windows commands, are marked as not verified next to the
  command itself.
- REQ-11: The three subagents review the change. An ADR records the image decisions, and the
  M8 report records measurements and everything NOT VERIFIED.

## Acceptance criteria

- AC-1 (REQ-1): `docker build` succeeds in CI. The runtime stage copies only the installed
  application from the build stage.
- AC-2 (REQ-2): A test in the normal suite reads the Dockerfile and fails if an external image
  has no exact tag or digest, if the uv version differs from the CI workflow, or if a
  `# syntax=` line exists. The build uses an option that fails if a package hash does not
  match or a package is not listed. The availability check is recorded in the plan.
- AC-3 (REQ-3): In the container, the user and group IDs are the fixed non-zero numbers, and
  the image configuration has the same user. All behaviour tests run with
  `--network none --read-only --cap-drop ALL --security-opt no-new-privileges`. A file named
  `json.py` or `releasenote.py` in the working directory is not imported.
- AC-4 (REQ-4):
  - The complete list of files in the build context equals the allowlist. The check runs on a
    copy of the repository with synthetic extra files: `.env`, a key file, and inside
    `src/releasenote/` a `.env`, an unlisted `.py` file, a data file and a subdirectory. The
    same check without `.dockerignore` does find the extra files.
  - An image built from that copy adds exactly the expected files to its base image, and
    no base file is changed or removed. `docker history` and the image configuration
    contain no marker.
  - The Python packages in the image are those of the base image plus `releasenote`. The
    Debian packages are the same as in the base image. `uv`, `ruff`, `pytest`,
    `pre-commit` and `hatchling` can be neither run nor imported.
- AC-5 (REQ-5): In the container:
  - `--help` gives 0; a missing `--current` gives 2.
  - A `feat` commit gives 0, `docs` gives 3, an invalid message gives 0 or 3 with a warning,
    and 4 with `--strict`.
  - NUL-separated stdin with `-i`, `-`, and a read-only mounted file give the same bytes.
  - UTF-8 text, a byte order mark and `\r\n` give the same result as outside the container.
  - Without `-i`, stdin is empty: the exit code is 3 and stdout is empty.
  - A missing file, and a file that the user may not read, give 2 without a traceback.
- AC-6 (REQ-6): For the golden example of Spec 002, two container runs and a run outside the
  container give identical stdout. A run with another time zone and locale does too.
- AC-7 (REQ-7): With the documented limit (`--memory` equal to `--memory-swap`), these inputs
  of 10 485 760 bytes, or slightly less, complete: two million short footers, long breaking
  footers, one description of `<`, digits only, and 100 000 messages. One byte more gives 2.
  The peak memory and the time of each are printed in the job log and copied to the report.
- AC-8 (REQ-7): With a limit far below the measured peak and no swap, the largest case is
  stopped for lack of memory. All of these must hold: Docker reports
  `State.OOMKilled` as true, the exit code is 137, and stdout is empty. Two control runs
  give 0 with `OOMKilled` false: a small input at the low limit, and the same large input
  at the documented limit.
- AC-9 (REQ-8): The CI job passes on the pull request, its log shows the number of container
  tests with none skipped, and the build checks report no warning. CI as a whole stays
  under 5 minutes (NFR-07).
- AC-10 (REQ-9): The diff of the workflow only adds the new job, and the diff of the Dependabot
  file only adds the Docker entry. `.claude/`, `AGENTS.md`, `CLAUDE.md`, `pyproject.toml`,
  `uv.lock`, `.pre-commit-config.yaml` and `src/` are unchanged, and all existing gates pass.
- AC-11 (REQ-10): `docs/docker.md` covers every topic of REQ-10. A test compares its exit codes,
  image name and memory limit with the values used by the container tests, and checks that
  every Windows command block has the marker `NOT VERIFIED`.
- AC-12 (REQ-11): Three valid review reports are stored, the ADR is accepted at H2, and the M8
  report has all sections of the template.

## Edge cases

- No `-i`: Docker gives an empty stdin, so the result looks like "no release" (3).
- `-t` together with a pipe: can change bytes or fail; documented, not supported.
- A Windows PowerShell pipe changes the bytes before Docker sees them: use a file.
- Docker's own exit codes 125, 126 and 127, and 137 after a kill: none of them is a
  `releasenote` code.
- A mounted file with owner-only permissions on Linux: unreadable for the image's user. Use
  stdin or `--user "$(id -u):$(id -g)"`.
- `-v` with a missing file creates a directory on the host; `--mount` reports an error.
- A reader that closes the pipe early (`| head`): Docker stands between the program and the
  reader, so the exit code of Spec 002 is not guaranteed.
- `date` in the container is UTC, like the default date of Spec 002.

*Correction (M10, 2026-12-26, approved by the owner): the line about `-v` and `--mount` above is the original text. It holds on Linux, where a test
checks it. It did not hold in scenario V-10 with Docker Desktop 4.103.0, Docker Engine 29.10.2, Windows 11 Home and the WSL2 backend: for a missing file
named by its Windows path, `--mount` created a directory too, and `releasenote` ended with exit code 2 instead of Docker with 125. Other versions and
setups were not tested. The acceptance criteria above and the tests do not change.*

## Open questions

None open. The human accepted every recommendation below at H1 (2026-12-23).

- Q-1: Where is the image built and tested? Recommended: only in GitHub Actions; nothing is
  installed locally, and the Windows commands stay NOT VERIFIED. Alternative: the owner
  installs Docker Desktop. That needs administrator rights to enable WSL 2, probably a
  restart, and acceptance of Docker's agreement. The requirements name Windows 11
  Enterprise, Pro and Education, not Home, which this machine has.
- Q-2: Pushes. The image can only be tested after a push. Recommended: after H2, approve
  commits and pushes to `feat/docker` and one draft pull request for the whole
  implementation. H3 then approves marking it ready for review. The merge stays human-only.
- Q-3: Base image. Recommended: `python:3.13.18-slim-trixie` with digest (glibc, like the CI
  machines; about 43 MB compressed). Alternative: Alpine (about 17 MB, musl instead of glibc).
- Q-4: Build packages. Recommended: `docker/build-constraints.txt` with exact versions and
  hashes for Hatchling and its five dependencies. They are used only in the build stage.
  Dependabot is not expected to update this file, so updates are manual.
- Q-5: CI and Dependabot changes. Recommended: one new job and one new `docker` entry. The
  entry ignores the uv image, whose version is raised together with the CI version. After
  the merge the owner adds the job to the required checks.
- Q-6: Memory limit. Recommended: document `--memory 1g --memory-swap 1g` if the Linux
  measurement leaves at least 20% free, otherwise ask again. The code is not optimised in M8.
- Q-7: FR-07 can be read as a Docker build on Windows too. Recommended: Linux only, and
  clarify FR-07. The image is a Linux container.
- Q-8: Image vulnerability scanner. Recommended: not in M8; it would add a tool and results
  that change without a code change. Digest updates come through Dependabot.

### Sources

Read on 2026-12-22:

- Build: https://docs.docker.com/build/building/best-practices/ (digests, `USER`, Dependabot),
  https://docs.docker.com/build/building/multi-stage/,
  https://docs.docker.com/build/concepts/context/ (ignore rules, last match wins; an
  allowlist is not described as a pattern, so AC-4 tests it),
  https://docs.docker.com/reference/build-checks/, https://docs.docker.com/reference/dockerfile/
- Run: https://docs.docker.com/engine/containers/run/ (125, 126, 127; 137 is not mentioned),
  https://docs.docker.com/engine/containers/resource_constraints/ (equal `--memory` and
  `--memory-swap` means no swap), https://docs.docker.com/engine/storage/bind-mounts/,
  https://docs.docker.com/engine/security/
- Python and uv: https://hub.docker.com/_/python,
  https://docs.astral.sh/uv/guides/integration/docker/,
  https://docs.astral.sh/uv/concepts/projects/build/
- Installation: https://docs.docker.com/desktop/setup/install/windows-install/,
  https://docs.docker.com/subscription/desktop-license/

## Approval

- Correction of the edge case about `--mount` approved by Krystian Styczeń, 2026-12-26: "I approve option A", with the conditions "Do not generalize this behavior to all Docker Desktop versions." and "Preserve the existing Linux acceptance criteria and automated tests." The status stays `Implemented`.
- Status set to `Implemented` on 2026-12-25 with the owner's permission (M10 plan, Q-7). The content did not change.
- Approved by Krystian Styczeń, 2026-12-23: "I approve H1 for Spec 003 and accept recommendations Q-1 through Q-8." with these clarifications, which are included above:
  - "Verify that all proposed image versions, digests and build dependencies are available." (REQ-2, AC-2; results in the plan)
  - "Use an explicit build-context allowlist and verify that unexpected files inside the source directory are excluded." (REQ-4, AC-4)
  - "Distinguish tools already present in the Python base image from additional build and development tools." (REQ-4, AC-4)
  - "Verify actual out-of-memory termination rather than relying solely on a non-zero exit code." (REQ-7, AC-8)
  - "Document any unverified local Windows commands." (REQ-10, AC-11)
  - The same message says: "Do not install Docker Desktop or modify Windows or WSL settings at this stage."
