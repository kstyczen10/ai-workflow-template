# Latest Milestone: M7 Demo Application `releasenote` (complete)

- Date: 2026-12-22
- Status: merged by the human. Spec 001: [#9](https://github.com/kstyczen10/ai-workflow-template/pull/9), `aab3335`. Spec 002: [#10](https://github.com/kstyczen10/ai-workflow-template/pull/10), `05e32b4`.
- Report: [M7-demo-application.md](M7-demo-application.md); Spec 001: [M7-spec001-progress.md](M7-spec001-progress.md); reviews in [M7-reviews/](M7-reviews/).
- Next: M8 Docker is **being planned**. [Spec 003](../../specs/003-docker-image/spec.md) is approved (H1, 2026-12-23). Its [plan](../../specs/003-docker-image/plan.md), [tasks](../../specs/003-docker-image/tasks.md) and [ADR-0015](../adr/0015-container-image-policy.md) await H2. Nothing is implemented.
- Previous: [M6-subagents.md](M6-subagents.md) (merged, PR #8, `7cd1b00`).

## Outcome (M7)

- `python -m releasenote --current X.Y.Z [FILE]` turns commit messages into a changelog section. Exit codes: 0 release, 2 error, 3 no release, 4 invalid message with `--strict`. See [releasenote.md](../releasenote.md), ADR-0013 and [ADR-0014](../adr/0014-changelog-rendering-and-cli-policy.md).
- Without `git log -z`, messages can be merged into one commit and give a wrong release level. This is a documented limit with regression tests.

## Verified

- CI run 51190670606 on `main` at `05e32b4`: 6/6 jobs passed. Linux: 1281 passed, 4 Windows-only tests skipped. Windows: 1279 passed, 6 Linux-only tests skipped. Python 3.12 and 3.13 each; line and branch coverage 100%.
- Three review rounds with all three subagents, and an independent review on the pull request, without blocking findings at the end.
- GitHub's renderer (`mode: gfm`, 119 synthetic texts): commit text creates no HTML, image, italics or strikethrough.

## NOT VERIFIED

- Peak memory on Linux (752 MiB was measured on Windows only). M8 plans to measure it.
- GitHub rendering with repository context (mentions, issue references) and other renderers.
- Carried over: the M6, M5 and M4 items in [M6-subagents.md](M6-subagents.md).

## M8 planning facts

- Docker is not installed on the development machine, and no WSL distribution is registered (Windows 11 Home). By decision (H1), nothing is installed locally; the image is built and tested only in GitHub Actions.
- The pinned image digests, build packages and hashes are available (checked 2026-12-23, see the plan). No Docker step has been run.

## Awaiting human approval

1. H2 for Spec 003: plan, tasks and ADR-0015.
2. Commit of the M7 merge record and the Spec 003 documents (with the first M8 commit, after H2).
3. Carried over: the M5 manual scenarios; owner steps (enable private vulnerability reporting; delete scratch folders).
