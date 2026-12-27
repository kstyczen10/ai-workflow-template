# ADR-0015: Container image policy

- Status: Accepted
- Date: 2026-12-23
- Related: specs/003-docker-image/, M8, ADR-0005, ADR-0007, ADR-0014

## Context

M8 adds a container image for `releasenote`. The program has no runtime dependency, reads a
file or stdin, writes to stdout, and has the exit codes 0, 2, 3 and 4.

Facts that shaped the decisions (checked on 2026-12-22 and 2026-12-23):

- Docker is not installed on the development machine. The image can be built and tested only
  in GitHub Actions, whose Ubuntu runner has Docker.
- A tag can move to another image; a digest cannot. A pinned digest gets no automatic fixes.
  Docker's documentation recommends Dependabot for updates.
- `uv.lock` does not contain the build backend. `uv build` can require hashes for it through a
  constraints file, and then refuses a wrong hash and an unlisted package.
- The Python slim image contains pip, a shell and Debian's package tools.
- `docker run` uses the exit codes 125, 126 and 127 itself. An exit code alone does not say
  that memory ran out; Docker reports that as `State.OOMKilled`.
- With `--memory` alone, a container may also use swap. Equal values of `--memory` and
  `--memory-swap` turn that off.
- `releasenote` needed up to 752 MiB for a 10 MiB input on Windows.

## Decision

1. **Base image:** `python:3.13.18-slim-trixie`, for the build and the runtime stage. Linux
   containers for `linux/amd64` only.
2. **Pinning:** external images by full version tag and digest; packages added for the build by
   exact version and hash in `docker/build-constraints.txt`. The uv version equals `UV_VERSION`
   in the workflow. No remote Dockerfile frontend.
   *Note (M10): `pyproject.toml` now also has pins for uv. The build ignores them with `--no-config`, so that this file is
   still checked on its own ([ADR-0018](0018-pinned-build-tools.md)).*
3. **Contents:** the runtime stage adds only the installed package to the base image. Tools of the
   base image stay and are documented. Tools added for building or development never reach
   the runtime stage. No virtual environment.
4. **Build context:** `.dockerignore` excludes everything and allows single files by name. A new
   module must be added there, and a test reminds of it.
5. **Runtime:** numeric user `10001:10001`, exec-form entry point, Python's isolated mode. The image
   works without network, capabilities and a writable root filesystem, and the documented
   commands use these restrictions.
6. **Memory:** the documentation recommends a limit without swap, 1 GiB if the Linux peak leaves at
   least 20% free. The image itself cannot set a limit. Tests prove a real out-of-memory stop
   with `OOMKilled`, not only with an exit code.
7. **CI:** one job builds and tests the image with the runner's Docker, without registry login,
   secrets or new actions. A skipped container test fails the job. The image is not published.
8. **Updates:** Dependabot proposes new base images. uv and the build constraints are updated by
   hand, together with the uv version of CI.

## Alternatives considered

- **Alpine base image:** about 17 MB instead of 43 MB compressed, but musl instead of glibc, which
  is not what the other CI jobs test.
- **Default Python image:** contains compilers and many packages that a pure Python program does not need.
- **Copy the source instead of building a wheel:** no build packages, but it would not test the
  package that `pyproject.toml` describes.
- **Allow `src/releasenote/**` in `.dockerignore`:** shorter, but any file left there would get into
  the build, and a stray module into the image.
- **Virtual environment in the runtime stage:** the usual way with uv, but it adds activation
  scripts and links for a single package without dependencies.
- **Docker's GitHub actions:** useful for caching and publishing; neither is needed here.
- **Local Docker Desktop:** needs WSL 2, administrator rights and acceptance of an agreement; its
  requirements do not name Windows Home. Not chosen for now.
- **Vulnerability scanner in CI:** an additional tool whose result changes without a change in the
  repository. Not part of M8.

## Consequences

- Every pull request tests the same image that a user can build.
- Problems of the Dockerfile appear only after a push.
- Local Windows commands stay NOT VERIFIED, and the documentation says so.
  *Note (M10, 2026-12-26): still true for CI, which does not execute them. The owner ran them by
  hand once (V-10 in [verification.md](../verification.md)).*
- A security fix of the base image arrives only when a Dependabot pull request is merged.
- Raising uv, Hatchling or the minor Python version is a manual change in several files.
- The owner must add the new job to the required checks after the merge.
