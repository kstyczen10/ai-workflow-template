# Spec 004 review: code-reviewer

Recorded on 2026-12-24 in the main Claude Code session (Windows). The `code-reviewer` subagent was
invoked explicitly with the Agent tool on a fresh review packet built by
`.claude/review/build_packet.py --base main`, with `--approve` for the four sensitive files that the
human listed at H2. This is the report of round 3, the final round. Findings of the
earlier rounds (critical/high/medium/low/info): 0/1/2/8/1, then 0/0/1/6/1. All
findings, their fixes and the changes made after this round are summarised in
[M9-adoption-guide.md](../M9-adoption-guide.md).

The report below is from the subagent's final message. It was checked with
`validate(report, packet)` and passed through `sanitize()` from
`tests/framework/agent_report.py`; nothing needed redaction. The manifest's merge base
is abbreviated to 12 characters, because `sanitize()` treats 40 hex characters as a token.

- Packet manifest: {"coverage": "complete", "excluded": [], "merge_base": "3c4098be82b8", "changes": [".claude/settings.json", ".mcp.example.json", "AGENTS.md", "CLAUDE.md", "CONTRIBUTING.md", "README.md", "docs/adr/0016-optional-mcp-policy.md", "docs/architecture.md", "docs/customization.md", "docs/mcp.md", "docs/quality-gates.md", "docs/reports/LATEST.md", "docs/reports/M8-docker.md", "docs/reports/M9-adoption-guide.md", "docs/requirements.md", "docs/roadmap.md", "docs/security-model.md", "docs/verification.md", "specs/003-docker-image/tasks.md", "specs/004-adoption-guide/plan.md", "specs/004-adoption-guide/spec.md", "specs/004-adoption-guide/tasks.md", "tests/framework/test_agents.py", "tests/framework/test_hook_registration.py", "tests/framework/test_mcp_policy.py", "tests/test_adoption_docs.py", "tests/test_claude_settings.py", "tests/test_links.py"]}

## Review: code-reviewer

- Packet: build/review/packet
- Coverage: complete
- Not reviewed: none
- Verdict: no-blocking-findings
- Findings: 0 critical, 0 high, 0 medium, 4 low, 2 info

### F-1: Step 3 container check uses a document that is only adapted in step 4

- Severity: low
- Category: correctness
- Location: docs/customization.md:95-98, docs/customization.md:102-103, docs/customization.md:231, docs/quality-gates.md:63-68
- Evidence: On the keep-Docker path, the demo's name (including `RELEASENOTE`) is replaced in the *Docker* group in steps 2 and 3. The step 3 check then says to run the container tests "as shown in quality-gates.md". That file is in the group *Documents* and is edited only in step 4, so it still shows `RELEASENOTE_IMAGE=releasenote:local`. Followed literally, the renamed tests would not see their variable. The document says they are then "one visible skip", so the check looks passed without testing the image. The skip after a rename is inferred, because `tests/container/` is not in the packet. The CI job remains as a backstop. Rehearsal B could not notice this, because the image was not built.
- Recommendation: In the *Keep* part of step 3, tell the reader to replace the name in the container section of `docs/quality-gates.md` before the check. Add that no container test may be skipped.
- Verification: Assumed

### F-2: Status texts claim more than the rehearsals covered

- Severity: low
- Category: documentation
- Location: docs/reports/LATEST.md:17, docs/reports/M9-adoption-guide.md:15, docs/reports/M9-adoption-guide.md:97-101, specs/004-adoption-guide/tasks.md:44
- Evidence: `LATEST.md` lists under "Verified": "The guide was followed in scratch copies for three paths, with the check of every step." The report says that path C covered "steps 1 to 3 only", that step 8 was not rehearsed, and that the image of B was not built, which is part of the step 3 check. The summary in line 15 of the report and the progress log make the same unqualified claim.
- Recommendation: State the scope in all three places: A and B for the local steps, C for steps 1 to 3, without step 8 and without the image build.
- Verification: Verified

### F-3: The path "replace the demo, keep Docker" was not rehearsed and is not listed as NOT VERIFIED

- Severity: low
- Category: documentation
- Location: docs/reports/M9-adoption-guide.md:97, docs/reports/M9-adoption-guide.md:149-155, docs/customization.md:81-84
- Evidence: The guide offers two package paths and two Docker choices. A is replace and drop, B is rename and keep, C is rename and drop. The fourth combination needs the most manual work, because `.dockerignore`, the Dockerfile and the container tests must be rewritten for another program. The report's NOT VERIFIED list names only "the image of a renamed project". AC-4 does not require this path, so the gap is in the disclosure.
- Recommendation: Add "replace the demo and keep Docker" to the NOT VERIFIED list in the report and in `LATEST.md`, or rehearse its local steps.
- Verification: Verified

### F-4: V-9 calls an ADR section the full list, but names effects that are missing there

- Severity: low
- Category: documentation
- Location: docs/verification.md:95, docs/roadmap.md:222-223
- Evidence: V-9 accepts links for `www.` addresses and `GH-123` and then says '"Known limits" in the ADR is the full list. Any other effect is a failure.' The "Known limits" section of ADR-0014 names bare URLs, e-mail addresses, `@name` and `#123`, but neither `www.` nor `GH-123`. Both are documented only in `docs/releasenote.md` (lines 134 and 137). The person who runs this release-blocking scenario gets two different criteria.
- Recommendation: Refer to the limits in `docs/releasenote.md` together with the ADR, or drop the statement that the ADR is the full list. Do not change the accepted ADR only for this.
- Verification: Verified

### F-5: The example command in the time targets names a deleted demo test after adoption

- Severity: info
- Category: documentation
- Location: docs/quality-gates.md:101-102, docs/customization.md:102-103, docs/customization.md:189-191
- Evidence: `docs/quality-gates.md` recommends `uv run --locked pytest tests/test_cli.py --no-cov`. The replace-the-demo path deletes `tests/test_cli.py`. Step 4 asks only for places "where it names the demo", and neither the leftover search in step 7 nor the link test finds this path. The measured times in the same section also describe the template, not the adopted project.
- Recommendation: Use a test that stays in adapted projects, for example `tests/test_smoke.py`, or name the section "Time targets" in step 4 of the guide.
- Verification: Verified

### F-6: The policy test and the MCP guide name different things to change

- Severity: info
- Category: maintainability
- Location: tests/framework/test_mcp_policy.py:3-4, docs/mcp.md:90-92
- Evidence: The module docstring says that a project which decides to use MCP "changes `EXAMPLE` and `test_no_project_server` on purpose, see docs/mcp.md". `docs/mcp.md` names only `test_no_project_server`. `EXAMPLE` describes `.mcp.example.json`, which does not have to change when a team adds its own `.mcp.json`.
- Recommendation: Name only `test_no_project_server` in the docstring, and say that `EXAMPLE` changes only when the example file itself changes.
- Verification: Verified
