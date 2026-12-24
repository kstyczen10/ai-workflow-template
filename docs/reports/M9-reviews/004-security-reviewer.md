# Spec 004 review: security-reviewer

Recorded on 2026-12-24 in the main Claude Code session (Windows). The `security-reviewer` subagent was
invoked explicitly with the Agent tool on a fresh review packet built by
`.claude/review/build_packet.py --base main`, with `--approve` for the four sensitive files that the
human listed at H2. This is the report of round 3, the final round. Findings of the
earlier rounds (critical/high/medium/low/info): 0/0/1/6/1, then 0/0/0/3/2. All
findings, their fixes and the changes made after this round are summarised in
[M9-adoption-guide.md](../M9-adoption-guide.md).

The report below is from the subagent's final message. It was checked with
`validate(report, packet)` and passed through `sanitize()` from
`tests/framework/agent_report.py`; nothing needed redaction. The manifest's merge base
is abbreviated to 12 characters, because `sanitize()` treats 40 hex characters as a token.

- Packet manifest: {"coverage": "complete", "excluded": [], "merge_base": "3c4098be82b8", "changes": [".claude/settings.json", ".mcp.example.json", "AGENTS.md", "CLAUDE.md", "CONTRIBUTING.md", "README.md", "docs/adr/0016-optional-mcp-policy.md", "docs/architecture.md", "docs/customization.md", "docs/mcp.md", "docs/quality-gates.md", "docs/reports/LATEST.md", "docs/reports/M8-docker.md", "docs/reports/M9-adoption-guide.md", "docs/requirements.md", "docs/roadmap.md", "docs/security-model.md", "docs/verification.md", "specs/003-docker-image/tasks.md", "specs/004-adoption-guide/plan.md", "specs/004-adoption-guide/spec.md", "specs/004-adoption-guide/tasks.md", "tests/framework/test_agents.py", "tests/framework/test_hook_registration.py", "tests/framework/test_mcp_policy.py", "tests/test_adoption_docs.py", "tests/test_claude_settings.py", "tests/test_links.py"]}

## Review: security-reviewer

- Packet: build/review/packet
- Coverage: complete
- Not reviewed: none
- Verdict: no-blocking-findings
- Findings: 0 critical, 0 high, 0 medium, 4 low, 1 info

### F-1: ADR and spec promise that every call asks, but a personal allow rule still applies

- Severity: low
- Category: documentation
- Location: docs/adr/0016-optional-mcp-policy.md:50-51, specs/004-adoption-guide/spec.md:233, docs/mcp.md:79-82
- Evidence: ADR-0016 says the documented command uses `--permission-mode default ...`, "so that every call asks". The spec's risk row relies on "the mode that asks". `--strict-mcp-config` limits which servers load; the packet does not say that it drops permission rules. `docs/security-model.md` (known gap 5) says that user and local settings are combined with the project rules and can add `allow` rules. An existing `mcp__microsoft-learn__...` rule would therefore send arguments unseen. `docs/mcp.md` warns that an approval made now can affect later sessions, but does not tell the reader to check for earlier approvals. H2 asked to avoid absolute guarantees about permission enforcement.
- Recommendation: In the ADR write "so that calls ask, unless your own settings already allow the tool". In `docs/mcp.md`, before the first question, add: run `/permissions` and check that no `allow` rule starts with `mcp__`.
- Verification: Verified

### F-2: Policy test misses an ignored .mcp.json in a subdirectory, while the spec says it finds the file however it was written

- Severity: low
- Category: tests
- Location: tests/framework/test_mcp_policy.py:117-120, specs/004-adoption-guide/spec.md:234
- Evidence: The test lists `git ls-files -co --exclude-standard` plus the names in the root folder. A `.mcp.json` in a subdirectory that Git ignores, for example below `build/`, is in neither list. `docs/security-model.md` states the narrower scope ("tracked or new file"), but the spec says "the test of AC-2 finds the file however it was written". The effect is small, because such a file is not committed.
- Recommendation: Correct the spec's risk row to "finds tracked and new files, and ignored ones only in the root", and add ignored subdirectories to the "Not covered" list in `docs/security-model.md`. Alternatively, extend the test to ignored files outside `.venv`.
- Verification: Verified

### F-3: Server check for agents and skills covers only the root .claude directory

- Severity: low
- Category: tests
- Location: tests/framework/test_mcp_policy.py:69-73, tests/framework/test_mcp_policy.py:126, tests/framework/test_mcp_policy.py:130
- Evidence: The check uses `ROOT.glob(".claude/agents/**/*.md")` and `ROOT.glob(".claude/skills/**/SKILL.md")`. A committed `sub/.claude/agents/x.md` with an inline `mcpServers` entry is not inspected, although nested `.mcp.json` and nested settings files are. That Claude Code loads nested agents when it is started in that folder is inferred, not shown in the packet. `unexpected_settings` also compares names case-sensitively, unlike `active_configurations`, so a spelling such as `.claude/Settings.local.json` is not reported.
- Recommendation: Select agent and skill files from `git_files("-co", "--exclude-standard")` at any depth, compare the settings paths in lower case, and add one failing control for each.
- Verification: Assumed

### F-4: Team instructions for the policy test can drop the check for nested files

- Severity: low
- Category: documentation
- Location: docs/mcp.md:90-92
- Evidence: The guide says to let `test_no_project_server` "compare the content of the root `.mcp.json` with the exact servers that you approved". It asks to keep "the checks for approving settings and literal credentials", but not the search at any depth and in any letter case that the same test does now. A team that follows the text literally can replace that search with a comparison of one file, and a second configuration in a subdirectory would then go unnoticed.
- Recommendation: Add: "Keep the search at any depth: the list of found files must be exactly the root `.mcp.json`."
- Verification: Verified

### F-5: No active server, secret or weakened rule found in the change

- Severity: info
- Category: security
- Location: .claude/settings.json:77, .mcp.example.json:1-8, tests/framework/test_hook_registration.py:27-30
- Evidence: The settings diff adds one `ask` line, `Edit(.mcp.json)`. The M3 hash constant is unchanged and no `allow`, `deny` or hook entry differs, so the permission change is only stricter by reading; the tests were not run in this review. The example has one https server without credentials or a local program. Credential-like strings in the packet are synthetic test values. No personal configuration and no instruction-like text that tries to steer a reviewer was found. The statements in `docs/mcp.md` about Claude Code and Microsoft Learn were compared only with the other documents in the packet, not with the official pages.
- Recommendation: No change needed. Keep the connection and the prompts for MCP tools marked NOT VERIFIED until V-12.
- Verification: Verified
