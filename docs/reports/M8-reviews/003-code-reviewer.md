# Spec 003 review: code-reviewer

Recorded on 2026-12-23 in the main Claude Code session (Windows). The `code-reviewer` subagent was
invoked explicitly with the Agent tool on a fresh review packet built by
`.claude/review/build_packet.py --base main`, with `--approve` for the two `.github/` files (part of
the plan approved at H2). This is the report of round 2, the final round. Findings of round 1
(critical/high/medium/low/info): 0/0/0/5/1. All findings and their fixes, including
the fixes made after this round, are summarised in [M8-docker.md](../M8-docker.md).

The report below is from the subagent's final message. It was checked with
`validate(report, packet)` and passed through `sanitize()` from
`tests/framework/agent_report.py`; nothing needed redaction. The manifest's merge base
is abbreviated to 12 characters, because `sanitize()` treats 40 hex characters as a token.

- Packet manifest: {"coverage": "complete", "excluded": [], "merge_base": "05e32b486da3", "changes": [".dockerignore", ".github/dependabot.yml", ".github/workflows/ci.yml", "Dockerfile", "README.md", "docker/build-constraints.txt", "docs/adr/0015-container-image-policy.md", "docs/architecture.md", "docs/docker.md", "docs/quality-gates.md", "docs/releasenote.md", "docs/reports/LATEST.md", "docs/reports/M7-demo-application.md", "docs/reports/M8-docker.md", "docs/requirements.md", "docs/roadmap.md", "specs/002-changelog-cli/tasks.md", "specs/003-docker-image/plan.md", "specs/003-docker-image/spec.md", "specs/003-docker-image/tasks.md", "tests/container/__init__.py", "tests/container/conftest.py", "tests/container/context.Dockerfile", "tests/container/docker_helpers.py", "tests/container/test_image.py", "tests/test_docker_files.py"]}

## Review: code-reviewer

- Packet: build/review/packet
- Coverage: complete
- Not reviewed: none
- Verdict: no-blocking-findings
- Findings: 0 critical, 0 high, 0 medium, 2 low, 1 info

### F-1: The history check depends on an earlier test having pulled the base image

- Severity: low
- Category: tests
- Location: tests/container/test_image.py:159, tests/container/test_image.py:437, tests/container/docker_helpers.py:175-178
- Evidence: `history_problems` calls `created_by(base_image())`, which runs `docker history` on the pinned base image. `docker history` needs a local image, and neither function pulls it. `test_configuration_adds_nothing_to_the_environment` and `test_image_size` do pull explicitly before they inspect the base image. In a full run, an earlier `docker create` of the base image provides it. If the `added-layer` case is run alone on a fresh Docker, it probably fails with "no such image", because a build does not necessarily store its base as a named local image. The missing pull was read in the code; the failure was not run.
- Recommendation: Pull the base image in one place, for example in a session-scoped fixture or a cached helper, and use it for every check that inspects the base image. Then remove the two separate `docker pull` calls.
- Verification: Assumed

### F-2: docs/docker.md claims more verified Linux commands than CI runs

- Severity: low
- Category: documentation
- Location: docs/docker.md:7-9, docs/docker.md:59, docs/docker.md:85-86, docs/reports/M8-docker.md:172
- Evidence: The introduction says CI "runs the Linux commands below in a new Git repository". `test_documented_linux_commands` runs only the two `docker run` blocks. The build runs in a separate CI step with another tag. The inline `> section.md` addition and the `--name NAME` plus `docker inspect --format "{{.State.OOMKilled}}" NAME` procedure are not run as written; the out-of-memory test uses `docker create` and plain `docker inspect`. REQ-10 asks for a marker next to commands that were not run, and the report's "Documented but untested" list omits these two.
- Recommendation: Say that CI runs the two `docker run` blocks for Linux and builds the image. Then either test the `docker inspect --format` command and the redirection, or mark them as not run in `docs/docker.md` and add them to section 11 of the report. Rejoin the broken line at lines 8-9 in the same edit.
- Verification: Verified

### F-3: The plan still describes the old step order of the CI job

- Severity: info
- Category: documentation
- Location: specs/003-docker-image/plan.md:109-114, .github/workflows/ci.yml:120-125
- Evidence: Step 1 of the plan includes `uv sync --locked` before the image build. The workflow now installs the environment after the build, on purpose ("so that no installed package can influence the image"). The progress log and section 5 of the report record the change, but the plan does not, although its runner row was corrected with a note.
- Recommendation: Move `uv sync --locked` to after step 4 in the plan, with a short note that review round 1 changed the order.
- Verification: Verified
