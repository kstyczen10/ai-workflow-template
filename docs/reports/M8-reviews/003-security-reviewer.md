# Spec 003 review: security-reviewer

Recorded on 2026-12-23 in the main Claude Code session (Windows). The `security-reviewer` subagent was
invoked explicitly with the Agent tool on a fresh review packet built by
`.claude/review/build_packet.py --base main`, with `--approve` for the two `.github/` files (part of
the plan approved at H2). This is the report of round 2, the final round. Findings of round 1
(critical/high/medium/low/info): 0/0/0/1/2. All findings and their fixes, including
the fixes made after this round, are summarised in [M8-docker.md](../M8-docker.md).

The report below is from the subagent's final message. It was checked with
`validate(report, packet)` and passed through `sanitize()` from
`tests/framework/agent_report.py`; nothing needed redaction. The manifest's merge base
is abbreviated to 12 characters, because `sanitize()` treats 40 hex characters as a token.

- Packet manifest: {"coverage": "complete", "excluded": [], "merge_base": "05e32b486da3", "changes": [".dockerignore", ".github/dependabot.yml", ".github/workflows/ci.yml", "Dockerfile", "README.md", "docker/build-constraints.txt", "docs/adr/0015-container-image-policy.md", "docs/architecture.md", "docs/docker.md", "docs/quality-gates.md", "docs/releasenote.md", "docs/reports/LATEST.md", "docs/reports/M7-demo-application.md", "docs/reports/M8-docker.md", "docs/requirements.md", "docs/roadmap.md", "specs/002-changelog-cli/tasks.md", "specs/003-docker-image/plan.md", "specs/003-docker-image/spec.md", "specs/003-docker-image/tasks.md", "tests/container/__init__.py", "tests/container/conftest.py", "tests/container/context.Dockerfile", "tests/container/docker_helpers.py", "tests/container/test_image.py", "tests/test_docker_files.py"]}

## Review: security-reviewer

- Packet: build/review/packet
- Coverage: complete
- Not reviewed: none
- Verdict: no-blocking-findings
- Findings: 0 critical, 0 high, 0 medium, 0 low, 1 info

### F-1: Documentation text and an environment value are run as an unrestricted shell script

- Severity: info
- Category: security
- Location: tests/container/test_image.py:591, tests/container/test_image.py:609-612, docs/quality-gates.md:68
- Evidence: The test takes every `shell` block of `docs/docker.md` that contains the text "run", replaces only the image name and runs the whole block with `/bin/bash -c`. `IMAGE` comes from `RELEASENOTE_IMAGE` and is inserted without quoting: `script = setup + block.replace(" releasenote --current", f" {IMAGE} --current")`. A later edit of the document therefore becomes code that runs in CI and on the machine of anyone who follows `docs/quality-gates.md`. The test checks the number of blocks and one occurrence of the image name, not the commands themselves. The impact is small: a pull request can already run code through the tests, the CI job has only `contents: read`, and the environment value is set by the caller. The current blocks contain only `git log` and `docker run` with the documented restrictions.
- Recommendation: Insert the image with `shlex.quote(IMAGE)`. Before running a block, assert that each of its lines starts with `git log ` or `docker run `, and add a short comment in the test that these blocks are executed, so that reviewers treat edits of them as code.
- Verification: Verified
