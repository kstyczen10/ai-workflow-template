# Latest Milestone: M8 Docker (complete, pending human review)

- Date: 2026-12-23
- Status: implemented, tested in CI and reviewed by the three subagents; **awaiting H3**. Draft pull request [#11](https://github.com/kstyczen10/ai-workflow-template/pull/11), branch `feat/docker`.
- Report: [M8-docker.md](M8-docker.md); reviews in [M8-reviews/](M8-reviews/); [Spec 003](../../specs/003-docker-image/spec.md), [ADR-0015](../adr/0015-container-image-policy.md).
- Next: M9 is not started and needs approval.
- Previous: [M7-demo-application.md](M7-demo-application.md) (merged, PR #9 `aab3335` and PR #10 `05e32b4`).

## Outcome (M8)

- A Linux image (`linux/amd64`) runs `releasenote` as user 10001 with the same bytes and exit codes as outside the container. Usage: [docker.md](../docker.md).
- The CI job `Docker image (build and test)` builds and tests it. The image is not published, and Docker is not installed on the development machine.

## Verified

- CI run 51218057282 at `70f3a9c`: 7/7 jobs, 50 container tests, none skipped. Later runs are in the pull request.
- Size 43.1 MB compressed, 114.8 MB unpacked; 34 kB added to the base image.
- Highest memory peak 773 MiB for a 10 MiB input (limit 1 GiB, no swap), 3.9 to 6.7 s. Docker job 67 to 102 s in the runs that passed.
- Two review rounds with all three subagents, without blocking findings.
- At 256 MiB, the kernel stops the command: `OOMKilled` true, code 137, empty stdout.

## NOT VERIFIED

- Docker commands on Windows, other architectures, other container programs.
- How Dependabot handles the new `docker` entry, until its first pull request.
- Carried over: GitHub rendering with repository context (M7); the M6, M5 and M4 items in [M6-subagents.md](M6-subagents.md).

## Awaiting human approval

1. H3: mark pull request #11 as ready for review.
2. H4: independent review and merge (human only).
3. After the merge, by the owner: add `Docker image (build and test)` to the required checks.
4. Carried over: the M5 manual scenarios; owner steps (enable private vulnerability reporting; delete scratch folders).
