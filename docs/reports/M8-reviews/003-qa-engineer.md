# Spec 003 review: qa-engineer

Recorded on 2026-12-23 in the main Claude Code session (Windows). The `qa-engineer` subagent was
invoked explicitly with the Agent tool on a fresh review packet built by
`.claude/review/build_packet.py --base main`, with `--approve` for the two `.github/` files (part of
the plan approved at H2). This is the report of round 2, the final round. Findings of round 1
(critical/high/medium/low/info): 0/0/2/7/2. All findings and their fixes, including
the fixes made after this round, are summarised in [M8-docker.md](../M8-docker.md).

The report below is from the subagent's final message. It was checked with
`validate(report, packet)` and passed through `sanitize()` from
`tests/framework/agent_report.py`; nothing needed redaction. The manifest's merge base
is abbreviated to 12 characters, because `sanitize()` treats 40 hex characters as a token.

- Packet manifest: {"coverage": "complete", "excluded": [], "merge_base": "05e32b486da3", "changes": [".dockerignore", ".github/dependabot.yml", ".github/workflows/ci.yml", "Dockerfile", "README.md", "docker/build-constraints.txt", "docs/adr/0015-container-image-policy.md", "docs/architecture.md", "docs/docker.md", "docs/quality-gates.md", "docs/releasenote.md", "docs/reports/LATEST.md", "docs/reports/M7-demo-application.md", "docs/reports/M8-docker.md", "docs/requirements.md", "docs/roadmap.md", "specs/002-changelog-cli/tasks.md", "specs/003-docker-image/plan.md", "specs/003-docker-image/spec.md", "specs/003-docker-image/tasks.md", "tests/container/__init__.py", "tests/container/conftest.py", "tests/container/context.Dockerfile", "tests/container/docker_helpers.py", "tests/container/test_image.py", "tests/test_docker_files.py"]}

## Review: qa-engineer

- Packet: build/review/packet
- Coverage: complete
- Not reviewed: none
- Verdict: no-blocking-findings
- Findings: 0 critical, 0 high, 0 medium, 5 low, 3 info

### F-1: The "hash" check of the untrusted-package builds is always true

- Severity: low
- Category: tests
- Location: tests/container/test_image.py:481-494, Dockerfile:13
- Evidence: The test ends with `assert "pluggy" in message and "hash" in message.lower(), message`. When a build step fails, Docker repeats the failed instruction in its output. That instruction contains `--require-hashes`, so "hash" is present whatever the cause. Only `pluggy` discriminates, and a failed download of pluggy would also name it. Both defects share one assertion, so the test does not show that "wrong hash" stopped for a mismatch and "unlisted package" for a missing entry. A build that ignored hashes would still be caught by the return code. That Docker echoes the instruction is inferred from its usual output, not from a log in the packet.
- Recommendation: Extend `test_build_refuses_an_untrusted_package` with one expected text per defect, copied from the uv error in the CI log. For input "wrong hash", expect the mismatch message with `pluggy==1.7.0`. For input "unlisted package", expect the message that pluggy has no pinned version or hash. Remove lines containing `--require-hashes` before matching.
- Verification: Assumed

### F-2: Some problem branches have no negative control

- Severity: low
- Category: tests
- Location: tests/container/test_image.py:138-143, tests/container/test_image.py:157-164, tests/container/test_image.py:374-378, tests/container/docker_helpers.py:164-172
- Evidence: The seven control images exercise `unexpected`, `removed` and `changed`, but never the `missing` branch of `content_problems` or the `different base layers` result of `history_problems`. `places_with` can also report `history` and `configuration`, but its control only asserts that `extra.py` is found. A file in the build context cannot normally put its text into the history or configuration, so the AC-4 marker check for those two places has not been shown to fail.
- Recommendation: Add two cases. (1) `test_checks_find_a_wrong_image[missing-module]`: insert `RUN rm <SITE>/releasenote/version.py` before `USER`; expect `missing <SITE>/releasenote/version.py` from the content check. (2) `test_marker_is_found_in_history_and_configuration`: build a temporary Dockerfile with `LABEL x=<MARKER>` added; expect `places_with(MARKER, image)` to contain both `history` and `configuration`.
- Verification: Verified

### F-3: Added files are compared by name only

- Severity: low
- Category: tests
- Location: tests/container/test_image.py:130-143, tests/container/test_image.py:370-373
- Evidence: `filesystem()` records type, mode, owner, size and hash, but for added paths `content_problems` uses only the names (`added - expected`, `expected - added`). A module with different content, owned by user 10001 or writable by everyone, would give no problem. The dirty-context test compares its modules with those of `IMAGE`, not with the repository, so a defect common to both images is missed. The behaviour tests cover content only indirectly. Plan step 4 of "Build context and contents" asks to compare names, types, sizes and hashes.
- Recommendation: Add `test_added_files_match_the_source`. Input: `filesystem(IMAGE)`. Expected: for each name in `MODULES`, the hash equals the SHA-256 of `src/releasenote/<name>`; every added path under `SITE` has owner 0:0 and no group or other write bit (`mode & 0o022 == 0`).
- Verification: Verified

### F-4: Docker's own exit codes are checked without their cause

- Severity: low
- Category: tests
- Location: tests/container/test_image.py:276-281
- Evidence: The test asserts only the numbers, for example `assert run(*BASE, options=missing)[0] == 125`. Code 125 is Docker's general failure code, so a mistyped option or a missing image gives the same result. The test would then pass without showing that a missing `--mount` source is reported, which is an edge case of the spec. Section 9 of the M8 report describes a similar mistake (a build that stopped for another reason).
- Recommendation: In `test_exit_codes_of_docker_itself`, also check stdout and stderr. For the missing source, expect code 125, empty stdout and `/does-not-exist` in stderr. For the two entry points, expect 126 with `/etc/passwd` in stderr and 127 with `/does-not-exist` in stderr.
- Verification: Verified

### F-5: The documented image name is compared with a constant that no container test uses

- Severity: low
- Category: tests
- Location: tests/container/docker_helpers.py:23-24, tests/test_docker_files.py:264-275, tests/container/test_image.py:608-609
- Evidence: AC-11 asks to compare the image name in `docs/docker.md` with the value used by the container tests. `IMAGE_NAME = "releasenote"` is read only by the static test. The container tests use `RELEASENOTE_IMAGE` and repeat the name as the literal `" releasenote --current"`. Changing the constant and the documentation together would leave the static test green, although the container test would then fail on its literal.
- Recommendation: Use `IMAGE_NAME` in `test_documented_linux_commands` for the count and the replacement, so that both tests depend on one value. Expected result: the same two blocks run, and a changed name fails if it is not changed everywhere.
- Verification: Verified

### F-6: The other time zone and locale of the golden test are not shown to matter

- Severity: info
- Category: tests
- Location: tests/container/test_image.py:294-297, Dockerfile:24
- Evidence: The run sets `TZ`, `LC_ALL=C` and `PYTHONUTF8=0`, but `BASE` contains `--date`, so the time zone cannot affect the output. The entry point uses `-I`, which ignores `PYTHONUTF8`, and Python normally selects UTF-8 mode itself for the C locale. AC-6 is met as written, and `test_default_date_is_utc` covers the time zone properly. The locale part probably cannot fail in this image.
- Recommendation: Keep the run. Add to `test_golden_output` a check that the setting is active: `run_python("import locale; print(locale.setlocale(locale.LC_ALL, ''))", options=other)` should print `C`. Alternatively, say in the docstring that the variation is only a smoke check.
- Verification: Assumed

### F-7: The report claims slightly more for the control image than the test asserts

- Severity: info
- Category: documentation
- Location: docs/reports/M8-docker.md:129-130, tests/container/test_image.py:348-349, tests/container/test_image.py:375-378
- Evidence: The report says that without `.dockerignore` "the checks find the synthetic files in the context and in the image". For the context, the test asserts all nine files. For the image, it asserts only `src/releasenote/extra.py`; nothing shows whether `.env`, `notes.txt` or `sub/hidden.py` reached that image.
- Recommendation: Write "find all synthetic files in the context and the unlisted module `extra.py` in the image", or extend the assertion to the other files that the CI log shows in that image.
- Verification: Verified

### F-8: The table of CI runs omits the first, failed run

- Severity: info
- Category: documentation
- Location: docs/reports/M8-docker.md:103-109, docs/reports/M8-docker.md:154, specs/003-docker-image/tasks.md:40
- Evidence: The table lists three runs, starting with 51214523402, and is followed by "All are below the 5 minutes of NFR-07". The first run, 51213998985, in which 3 of 42 container tests failed, appears only in section 9 without its number, and in the tasks file. The other checked figures are consistent: the test functions and parameters give 48 container tests, the input sizes match the generators, and 773 MiB of 1024 MiB leaves 24.5% free. The CI logs are not in the packet, so the measurements themselves could not be checked.
- Recommendation: Add a row for run 51213998985 at `28d94a0` with its durations and result, or state above the table that the first run is described in section 9.
- Verification: Verified
