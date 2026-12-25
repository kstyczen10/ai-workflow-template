# Plan 003: Docker image for releasenote

- Status: Implemented
- Feature: 003-docker-image
- Spec: [spec.md](spec.md)

## Approach

One `Dockerfile` with three stages: a named stage for uv, a build stage that makes and
installs the wheel, and a runtime stage that gets only the installed package. The
application code does not change (REQ-1).

```dockerfile
FROM ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f AS uv

FROM python:3.13.18-slim-trixie@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534 AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_PYTHON=/usr/local/bin/python UV_PYTHON_DOWNLOADS=never UV_NO_CACHE=1
WORKDIR /src
COPY pyproject.toml README.md LICENSE ./
COPY docker/build-constraints.txt docker/
COPY src/releasenote/ src/releasenote/
RUN uv build --wheel --build-constraint docker/build-constraints.txt --require-hashes -o /dist
RUN --network=none uv pip install --no-index --no-deps --target /opt/site /dist/*.whl \
    && rm /opt/site/.lock

FROM python:3.13.18-slim-trixie@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534
COPY --from=build /opt/site/ /usr/local/lib/python3.13/site-packages/
WORKDIR /work
USER 10001:10001
ENTRYPOINT ["/usr/local/bin/python", "-I", "-m", "releasenote"]
```

This text has not been built. It is a proposal; changes needed in CI are recorded in the
progress log, and a change of a decision goes back to the human.

- **No virtual environment** in the runtime stage. The package goes into the
  `site-packages` of the image, so the image adds only the seven modules, the package
  metadata and `/work`.
- **`-I` (isolated mode)** ignores `PYTHON*` variables and the working directory, so a mounted
  directory cannot replace a module (REQ-3).
- **`USER 10001:10001`** is numeric and needs no user entry. The process needs no home
  directory and no writable path (REQ-3).
- **`.dockerignore`** starts with `*` and then names 11 files: `pyproject.toml`, `README.md`,
  `LICENSE`, `docker/build-constraints.txt` and the seven modules of `src/releasenote/`. There
  is no pattern for the directory, so a new module must be added by name. A test in the
  normal suite fails if the list and the modules differ (REQ-4).

### Availability of the pinned inputs (REQ-2)

Checked on 2026-12-23 [Verified]:

| Input | Pinned value | How it was checked |
|---|---|---|
| Base image | `python:3.13.18-slim-trixie`, index `sha256:608ead88…36534`, `linux/amd64` 43.1 MB compressed | Docker Hub API: tag active, updated 2026-12-19; `3.13-slim` has the same digest |
| uv image | `ghcr.io/astral-sh/uv:0.14.0`, index `sha256:63f07325…f2c7f` | `gh attestation verify` accepts the signed attestation of `astral-sh/uv`; Docker Hub `astral/uv:0.14.0` has the same digest |
| Build packages | `hatchling 1.33.0`, `packaging 26.4`, `pathspec 1.1.1`, `pluggy 1.7.0`, `tomlkit 0.15.3`, `trove-classifiers 2026.9.21.13` | downloaded without cache for Linux with required hashes; wheel built with them |
| Runner | `ubuntu-latest` was `ubuntu-26.04`: Docker 29.4.2, Buildx 0.39.1 | log of the first CI run; before H2 this row wrongly said `ubuntu-24.04` with Docker 28.0.4, from GitHub's documentation |

Also measured in a scratch copy on Windows with uv 0.14.0 [Verified]: `--require-hashes` stops
the build for a wrong hash and for a package that is not listed; four builds in two ways
gave the same wheel (`51cd67d0…12d2`); the installed files are the seven modules, the
metadata and one `.lock` file, which the build stage removes.

Pulling the images and everything that needs Docker was checked by the first CI run (T-6).

### Base image and added tools (REQ-4)

| Group | Examples | In the runtime image |
|---|---|---|
| Python base image | Python, pip, `idle`, `pydoc`; Debian's shell, `apt`, `dpkg`, Perl base; `ca-certificates`, `netbase`, `tzdata` | yes, unchanged |
| Added for building | uv, Hatchling and its five dependencies | no, only in the stages `uv` and `build` |
| Development | pytest, pytest-cov, Ruff, pre-commit | no, not in any stage |
| This project | `releasenote` | yes |

Removing pip from the runtime stage would not make the image smaller, because the base layer
stays. It is documented instead. The examples come from the official Dockerfile of the image;
the first CI run records the real lists.

## Changes

| File | Change | Requirements |
|---|---|---|
| `Dockerfile` | create | REQ-1, REQ-2, REQ-3 |
| `.dockerignore` | create: allowlist by file name | REQ-4 |
| `docker/build-constraints.txt` | create: six exact versions with hashes, and the command that made it | REQ-2 |
| `tests/test_docker_files.py` | create: static checks, run on every platform without Docker | REQ-2, REQ-3, REQ-4, REQ-8, REQ-9, REQ-10 |
| `tests/container/test_image.py`, `tests/container/conftest.py` | create: container tests, only with `RELEASENOTE_IMAGE` | REQ-1, REQ-3 to REQ-7 |
| `tests/container/context.Dockerfile` | create: `FROM scratch` and `COPY . /`, to list the build context | REQ-4 |
| `.github/workflows/ci.yml` | modify: add the job `docker`; nothing else | REQ-8, REQ-9 |
| `.github/dependabot.yml` | modify: add the ecosystem `docker`; nothing else | REQ-9 |
| `docs/docker.md` | create: user documentation | REQ-10 |
| `README.md`, `docs/releasenote.md`, `docs/architecture.md`, `docs/quality-gates.md` | modify: links, layout, the new job and the new required check | REQ-10 |
| `docs/requirements.md` | modify: FR-07, the Docker build runs on Linux (Q-7) | REQ-8 |
| `docs/adr/0015-container-image-policy.md` | create (accepted at H2) | REQ-11 |
| `tests/framework/test_agents.py`, `docs/reports/M8-reviews/` | modify, create: review reports and their check | REQ-11 |
| `docs/reports/M8-docker.md`, `docs/reports/LATEST.md`, `docs/roadmap.md` | create or modify: report and status | REQ-11 |

Not changed: `src/`, `scripts/`, `.claude/`, `pyproject.toml`, `uv.lock`,
`.pre-commit-config.yaml`, `AGENTS.md`, `CLAUDE.md`. If one of these turns out to need a change,
work stops and the human is asked.

### The CI job (REQ-8)

Name: `Docker image (build and test)`, `ubuntu-latest`, 15 minutes at most, the existing workflow
permissions (`contents: read`). It uses the two actions that the workflow already pins and
the Docker of the runner. Steps:

1. Check out, set up uv.
2. `docker version` and `docker buildx version`, for the record.
3. `docker build --check --build-arg BUILDKIT_DOCKERFILE_CHECK=error=true .`: any violation fails.
4. `docker build --platform linux/amd64 --tag releasenote:ci .`
5. `uv sync --locked`, after the image build since review round 1, so that no installed package can
   influence the image.
6. `RELEASENOTE_IMAGE=releasenote:ci uv run --locked pytest tests/container --no-cov`, with the
   measurements printed.

With `RELEASENOTE_IMAGE` set, `conftest.py` turns every skip into a failure, and missing Docker is
an error. Without it, the container tests are one visible skip in the normal suite, and
the thresholds and the other jobs stay the same.

### Dependabot (REQ-9)

A weekly `docker` entry for `/`. It ignores `ghcr.io/astral-sh/uv`, because that version changes
together with `UV_VERSION` in the workflow, and minor and major versions of `python`, because
the path `python3.13` is in the Dockerfile. Docker's documentation recommends Dependabot for
updating tags and digests. How it treats this tag form is NOT VERIFIED until it opens its
first pull request. Its pull requests run the same CI and only the human merges them.

## Decisions

- ADR-0015 (`docs/adr/0015-container-image-policy.md`, accepted at H2) records the image policy and Q-1
  to Q-8.
- P-1: plain Docker commands instead of the Docker actions, so there is no new third-party
  code in CI. There is no layer cache; the build is small.
- P-2: container tests are pytest tests, not a shell script. They can compare bytes, and the
  same process is run inside and outside the container.
- P-3: build checks fail only in CI, through the build argument. A `# check=error=true` line in
  the Dockerfile could break a user's build when a newer Docker adds a check.
- P-4: the low limit for the out-of-memory test is 256 MiB, about a third of the peak on Windows. If
  the Linux measurement is below 384 MiB, a lower value is chosen and recorded.
- P-5: Q-6 is decided by the cgroup value: 1 GiB is documented if the highest `memory.peak` is
  at most 819 MiB. Otherwise work stops and the human is asked.
- The build packages of `docker/build-constraints.txt` are the only new pinned packages. They
  are used only in the build stage and are not in `uv.lock`.

## Test strategy

Static tests are written before the files they check. Container tests can run only in CI. An
incomplete Dockerfile is never committed (H2). Instead, the tests build temporary
**negative-control images** from changed copies of the real Dockerfile: without `USER`,
without `-I`, and with a build tool copied into the runtime stage. The checks that pass for
the real image must report a problem for these images. They are removed after the test.

Every build and run names `--platform linux/amd64`, and a test checks the architecture in the
image configuration and in the running container (H2).

All container runs use `--network none --read-only --cap-drop ALL --security-opt
no-new-privileges` and a time limit of 120 seconds that only stops a hanging test.

| AC | Tests | Cases |
|---|---|---|
| AC-1 | CI step; `test_image.py` | the build succeeds; the runtime stage has one `COPY --from=build` |
| AC-2 | `test_docker_files.py` | every `FROM` has a full version tag and a 64-digit digest, or names an earlier stage; both Python stages are equal; uv version equals `UV_VERSION`; no `# syntax=`; every constraint has `==` and a hash; `--require-hashes` is present |
| AC-3 | both files | `USER` numeric and not 0; `id -u` and `id -g`; image configuration; exec-form entry point with `-I`; mounted `json.py` and `releasenote.py` are not used; a write to `/` fails |
| AC-4 | both files | see "Build context and contents" |
| AC-5 | `test_image.py` | all cases of the criterion, compared with `python -m releasenote` on the host |
| AC-6 | `test_image.py` | golden example twice in the container and once outside; other `TZ` and `LC_ALL` |
| AC-7 | `test_image.py` | see "Memory" |
| AC-8 | `test_image.py` | see "Out of memory" |
| AC-9 | CI log; `test_docker_files.py` | job present with the expected name and permissions; no skipped container test; run time from the log |
| AC-10 | `git diff main`; all gates | the workflow and Dependabot diffs only add lines; protected files unchanged |
| AC-11 | `test_docker_files.py` | exit codes, image name and limit in `docs/docker.md`; every Windows block marked |
| AC-12 | `tests/framework/test_agents.py`; review of the report | three valid reports; ADR status; all report sections |

### Build context and contents (AC-4)

1. Copy the 11 allowed files and `.dockerignore` into a temporary directory and add
   synthetic files with a unique marker text: `.env`, `id_rsa`, `tests/x.py`, and inside
   `src/releasenote/`: `.env`, `extra.py`, `notes.txt`, `sub/hidden.py`.
2. Build `context.Dockerfile` with that directory as context and export the result as files.
   The list must equal the 11 allowed files.
3. Positive control: the same without `.dockerignore`. The list must contain all synthetic files.
   This shows that step 2 can fail.
4. Build the real image from the same directory. Export the file systems of a container of
   this image and of the base image, and compare names, types, sizes and hashes. Added: the
   seven modules, the metadata files and `/work`. Changed or removed: none.
5. Search the added files, `docker history --no-trunc` and the image configuration for the marker.
6. Compare the Python packages and the `dpkg-query` lists of both images. Check that `uv`, `ruff`,
   `pytest`, `pre-commit` and `hatchling` can be neither found nor imported.

### Memory (AC-7)

Inputs are generated in a temporary directory and mounted read-only. Each case runs with
`--memory 1g --memory-swap 1g` (equal values mean no swap). A small wrapper in the container
starts the command and prints the peak: `memory.peak` of the cgroup, and the largest resident
size of the child. There is no pass limit on time. The job log and the report record image
size (with the base image for comparison), peak memory, execution time and the duration of the
CI job and of the whole run (H2).

### Out of memory (AC-8)

A non-zero exit code alone does not prove the cause. The container therefore runs without
`--rm`, is inspected, and is then removed:

| Run | Limit | Expected |
|---|---|---|
| two million short footers | 256 MiB | `State.OOMKilled` true, `State.ExitCode` 137, empty stdout |
| small input | 256 MiB | `OOMKilled` false, 0 |
| two million short footers | 1 GiB | `OOMKilled` false, 0 |

Docker's API defines `OOMKilled` as: a process in the container has been killed because it ran
out of memory. The command is the only process here, without the wrapper of the memory test.

### Edge cases

| Edge case in the spec | Covered by |
|---|---|
| no `-i` | `test_image.py`: 3 and empty stdout |
| `-t` with a pipe; PowerShell pipe | documentation only |
| 125, 126, 127 and 137 | `test_image.py`: a missing mount source and a missing command; the out-of-memory test |
| file with owner-only permissions | `test_image.py`: 2 without `--user`, 0 with it |
| `-v` with a missing file | documentation only; examples use `--mount` |
| reader closes early | documentation only |

### Not verifiable in M8

Windows commands (Docker Desktop), other architectures, and other container programs. The
documentation marks each Windows command as NOT VERIFIED.

## Risks and rollback

- **Errors appear only after a push.** Static tests catch what they can. Q-2 allows pushes to
  `feat/docker` after H2. Each push is reported.
- **`*` with later exceptions** is not described as a pattern in Docker's documentation. AC-4 tests
  the result with a control.
- **Pinned images get no automatic fixes.** Dependabot proposes new digests; until one is merged,
  the image keeps known problems of its base.
- **A pinned digest can disappear** from a registry. The build then fails; it never falls back.
- **Linux memory differs from Windows.** P-5 stops the work if 1 GiB is not enough.
- **The runner's Docker changes** without a commit. New build checks could fail CI; the fix is
  then a normal change.
- **CI time:** the job is expected to stay below the Windows jobs; the 5 minutes of NFR-07 are
  checked.
- **Rollback:** all files are new except for added lines in the workflow, Dependabot and documents.
  Reverting the merge commit removes M8. The owner must first remove the job from the
  required checks, or no pull request could be merged.

## Approval

- Status set to `Implemented` on 2026-12-25 with the owner's permission (M10 plan, Q-7). The content did not change.
- Approved by Krystian Styczeń, 2026-12-23: "I approve H2 for Spec 003, including decisions P-1 through P-5, the implementation plan, tasks and ADR-0015." with these clarifications, which are included above:
  - "Use temporary negative-control images rather than deliberately committing an incomplete Dockerfile."
  - "Build and test the intended linux/amd64 image explicitly."
  - "Record actual image size, peak memory, execution time and CI duration."
  - "Preserve the existing application code, dependencies, permissions and quality gates."
  - The same message authorises "M8-related commits and pushes to feat/docker and opening one draft pull request for CI-based verification, subject to the existing permission rules", and says: "Do not merge, install Docker locally, publish an image or start M9."
