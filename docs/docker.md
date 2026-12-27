# Running `releasenote` in a container

The image runs the same command as [releasenote.md](releasenote.md), without a local Python.
It is a Linux container for `linux/amd64`. It is not published; build it from a clone of this
repository. Decisions: [ADR-0015](adr/0015-container-image-policy.md).

For every pull request, CI builds the image on Ubuntu and runs the two `docker run` examples for
Linux in a new Git repository, with the output saved to a file.

**CI does not execute the documented Windows Docker commands.** Automated tests check only parts
of their text, for example the image name and the restrictions. The commands are marked
`NOT VERIFIED in CI`. The owner ran them by hand once, on 2026-12-26, with the versions named in
[Input from a file](#input-from-a-file).

## Build

```shell
docker build --platform linux/amd64 --tag releasenote .
```

```powershell
# NOT VERIFIED in CI; run by hand on Windows on 2026-12-26
docker build --platform linux/amd64 --tag releasenote .
```

## Input from stdin

```shell
git log -z --format=%B v1.2.3..HEAD | docker run --rm -i --network none --read-only --cap-drop ALL --security-opt no-new-privileges --memory 1g --memory-swap 1g releasenote --current v1.2.3
```

- **`-i` is required.** Without it, Docker gives the command an empty input. The result
  looks like "no release" (exit code 3).
- Do not use `-t` with a pipe. It can change the bytes or fail.
- `-z` is required too, see [Always use `-z`](releasenote.md#always-use--z).
- The options `--network none` to `no-new-privileges` are restrictions. The command needs
  no network, no Linux capability and no writable file system. The image runs as user
  10001, not as root.
- In Windows PowerShell, do not use a pipe: it decodes and rewrites the text before Docker
  gets it. Use a file.

## Input from a file

```shell
git log -z --format=%B --output=commits.bin v1.2.3..HEAD
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --memory 1g --memory-swap 1g --mount "type=bind,src=$PWD/commits.bin,dst=/work/commits.bin,readonly" releasenote --current v1.2.3 commits.bin
```

```powershell
# NOT VERIFIED in CI; run by hand on Windows on 2026-12-26
git log -z --format=%B --output=commits.bin v1.2.3..HEAD
if ($LASTEXITCODE -ne 0) {
    Write-Error "git log failed. Docker was not started."
} elseif (-not (Test-Path -LiteralPath "$PWD\commits.bin" -PathType Leaf)) {
    Write-Error "commits.bin is missing or is not a file. Docker was not started."
} else {
    docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --memory 1g --memory-swap 1g --mount "type=bind,src=$PWD/commits.bin,dst=/work/commits.bin,readonly" releasenote --current v1.2.3 commits.bin
}
```

- Delete `commits.bin` afterwards; do not commit it.
- On Linux, user 10001 must be able to read the file. If only you may read it, the command
  reports "Permission denied" (exit code 2). Use stdin, or add
  `--user "$(id -u):$(id -g)"`.
- Use `--mount`, not `-v`: if the file is missing, `-v` creates a directory with its name.
  On Linux, `--mount` reports an error instead (exit code 125).
- On Windows, keep both checks. With Docker Desktop 4.103.0 (Docker Engine 29.10.2,
  Windows 11 Home, WSL2 backend), `--mount` also created a directory for a missing file,
  and `releasenote` ended with exit code 2. Other versions and setups were not tested.
- If a check refuses, read its message: `$LASTEXITCODE` does not describe it. A failed
  `git log` can leave an empty `commits.bin`.

## Save the output

The output is UTF-8 with `\n` line endings. In a POSIX shell, add `> section.md` to the command.
Windows PowerShell 5.1 changes the encoding when it redirects, so let `cmd` do it:

```powershell
# NOT VERIFIED in CI; run by hand on Windows on 2026-12-26
git log -z --format=%B --output=commits.bin v1.2.3..HEAD
if ($LASTEXITCODE -ne 0) {
    Write-Error "git log failed. Docker was not started."
} elseif (-not (Test-Path -LiteralPath "$PWD\commits.bin" -PathType Leaf)) {
    Write-Error "commits.bin is missing or is not a file. Docker was not started."
} else {
    cmd /c 'docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --memory 1g --memory-swap 1g --mount "type=bind,src=%CD%\commits.bin,dst=/work/commits.bin,readonly" releasenote --current v1.2.3 commits.bin > section.md'
}
```

The redirection creates the file even if the command fails. Check the exit code before you
use it. If the reader of a pipe ends early (`| head`), the exit code is not reliable.

If a check in the Windows example refuses, Docker does not start, and a `section.md` from an
earlier run stays unchanged. Use the file only if no "Docker was not started" message appeared
and Docker returned exit code 0. The exit code alone is not enough: after a refusal,
`$LASTEXITCODE` is still the one of `git log`, which can be 0.

Without `--date`, the date is today in UTC. Give it for repeatable output.

## Exit codes

| Code | From | Meaning |
|---|---|---|
| 0 | `releasenote` | Release: the section was written |
| 2 | `releasenote` | Usage, input, version or output error |
| 3 | `releasenote` | No release, or `-i` was forgotten |
| 4 | `releasenote` | `--strict` and at least one invalid message |
| 125 | Docker | Docker itself failed, for example a wrong option or, on Linux, a missing file for `--mount` |
| 126 | Docker | The program in the container cannot be executed |
| 127 | Docker | The program in the container was not found |
| 137 | Docker | The container was killed, for example for lack of memory |

An exit code of 137 does not say why. To see it, run without `--rm` and with
`--name NAME`, then read `docker inspect --format "{{.State.OOMKilled}}" NAME`.

## Memory

Use `--memory 1g --memory-swap 1g`. Equal values mean that the container cannot use swap.
Extreme inputs of 10 MiB fit into this limit; the measured values are in the
[M8 report](reports/M8-docker.md). The image cannot set a limit itself.

If the limit is too low, the kernel stops the command. stdout is then empty and the exit code
is 137.

## What the image contains

| Group | Examples | In the image |
|---|---|---|
| Python base image (Debian) | Python, pip, `sh`, `apt`, `dpkg` | yes, unchanged |
| `releasenote` | the installed package | yes |
| Added for the build | uv, Hatchling and its dependencies | no |
| Development tools | pytest, Ruff, pre-commit | no |

The build can only use the files that [.dockerignore](../.dockerignore) names one by one. Add a
new module there; a test fails if it is missing.

For the versions and hashes of the build tools, only `docker/build-constraints.txt` counts. The option `--no-config` in the `Dockerfile` makes uv ignore its settings in `pyproject.toml`, which
contain the same pins. Without the option, a wrong or missing entry in the Docker list would not stop the build. The package data and the build backend
in `pyproject.toml` still count. Reasons: [ADR-0018](adr/0018-pinned-build-tools.md).

## Update the pinned versions

| Input | Where | How |
|---|---|---|
| Python base image | `Dockerfile`, two lines | Dependabot is set up to propose patch versions and new digests |
| New minor version of Python | `Dockerfile`, also the path `python3.13` | by hand |
| uv | `Dockerfile` and `UV_VERSION` in `.github/workflows/ci.yml` | by hand, together |
| Hatchling and its dependencies | `docker/build-constraints.txt` and `pyproject.toml` | by hand, together: [Build tools](quality-gates.md#build-tools) |

A pinned image gets no fixes until someone merges an update.

## Not verified

- The Windows commands in CI, and by hand with other versions or setups than the one named in
  [Input from a file](#input-from-a-file).
- Other architectures than `linux/amd64`, other container programs, and macOS.
- Which version of PowerShell was used by hand on 2026-12-26: it was not recorded.
- A Dependabot update that changes tag and digest together. Updates of the digest alone were
  seen, here and in a separate repository, see V-11 in [verification.md](verification.md).
