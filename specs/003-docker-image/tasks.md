# Tasks 003: Docker image for releasenote

- Status: Approved (2026-12-23, Krystian Styczeń)
- Feature: 003-docker-image
- Plan: [plan.md](plan.md)

## Tasks

Tests come first. A task that needs Docker is done only when CI has run it; until then it
stays unchecked.

- [x] T-1 (REQ-8, REQ-11, AC-9, AC-12): After H2, record the approval, set ADR-0015 to `Accepted`, and clarify FR-07 (Q-7).
- [ ] T-2 (REQ-2, REQ-3, REQ-4, AC-2, AC-3, AC-4): Write `tests/test_docker_files.py` for the Dockerfile, the constraints and the allowlist. The tests must fail.
- [ ] T-3 (REQ-2, AC-2): Create `docker/build-constraints.txt`. Check again that the image digests and packages are available.
- [ ] T-4 (REQ-4, AC-4): Create `.dockerignore` and `tests/container/context.Dockerfile`.
- [ ] T-5 (REQ-3, REQ-5, REQ-6, AC-3, AC-5, AC-6): Write the container tests for user, isolation, behaviour, exit codes and identical bytes, and the rule that turns skips into failures.
- [ ] T-6 (REQ-1, REQ-8, REQ-9, AC-1, AC-9, AC-10): Add the CI job and the Dependabot entry. Commit, push and open the draft pull request (Q-2). Temporary negative-control images show that the related tests can fail; no incomplete Dockerfile is committed.
- [ ] T-7 (REQ-1, REQ-2, REQ-3, AC-1, AC-2, AC-3): Write the complete `Dockerfile`, built and tested for `linux/amd64`. All container tests written so far pass in CI.
- [ ] T-8 (REQ-4, AC-4): Add the context and content tests with the synthetic files, the control run and the comparison with the base image. Record the real lists of base tools.
- [ ] T-9 (REQ-7, AC-7): Add the measurements of memory, time and image size. Record them and the CI duration. Stop and ask if the peak is above 819 MiB.
- [ ] T-10 (REQ-7, AC-8): Add the out-of-memory test with `OOMKilled`, exit code 137 and both control runs.
- [ ] T-11 (REQ-10, AC-11): Write `docs/docker.md` with the marked Windows commands, its test, and the links from the other documents.
- [ ] T-12 (REQ-8, REQ-9, AC-9, AC-10): Run all local gates on Python 3.12 and 3.13 and check the CI log: no skipped container test, no build warning, total time below 5 minutes. Confirm that protected files are unchanged.
- [ ] T-13 (REQ-11, AC-12): Build the review packet (with the human's approval for the two `.github/` files) and run the three subagents. Fix the findings, repeat after substantive fixes, store the reports and extend their test.
- [ ] T-14 (REQ-11, AC-12): Write the M8 report, `LATEST.md` and the roadmap, with everything NOT VERIFIED. Ask for H3 (pull request ready for review). Independent review and merge stay with the human (H4).

## Quality gate

Run after every task, from `AGENTS.md`:

- `uv run --locked ruff check`
- `uv run --locked ruff format --check`
- `uv run --locked pytest`

## Progress log

- 2026-12-23: Spec 003 approved (H1) with clarifications, which are now in the spec. Image digests and build packages checked. Plan, tasks and ADR-0015 drafted for H2. No Docker file written.
- 2026-12-23: H2 approved with clarifications (negative-control images instead of an incomplete Dockerfile, explicit `linux/amd64`, recorded measurements); plan and tasks changed. T-1 done.

## Approval

- Approved by Krystian Styczeń, 2026-12-23: H2, together with the plan; see its approval record.
