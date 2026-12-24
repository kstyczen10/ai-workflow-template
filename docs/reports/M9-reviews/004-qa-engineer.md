# Spec 004 review: qa-engineer

Recorded on 2026-12-24 in the main Claude Code session (Windows). The `qa-engineer` subagent was
invoked explicitly with the Agent tool on a fresh review packet built by
`.claude/review/build_packet.py --base main`, with `--approve` for the four sensitive files that the
human listed at H2. This is the report of round 3, the final round. Findings of the
earlier rounds (critical/high/medium/low/info): 0/1/3/9/1, then 0/0/0/9/2. All
findings, their fixes and the changes made after this round are summarised in
[M9-adoption-guide.md](../M9-adoption-guide.md).

The report below is from the subagent's final message. It was checked with
`validate(report, packet)` and passed through `sanitize()` from
`tests/framework/agent_report.py`; nothing needed redaction. The manifest's merge base
is abbreviated to 12 characters, because `sanitize()` treats 40 hex characters as a token.

- Packet manifest: {"coverage": "complete", "excluded": [], "merge_base": "3c4098be82b8", "changes": [".claude/settings.json", ".mcp.example.json", "AGENTS.md", "CLAUDE.md", "CONTRIBUTING.md", "README.md", "docs/adr/0016-optional-mcp-policy.md", "docs/architecture.md", "docs/customization.md", "docs/mcp.md", "docs/quality-gates.md", "docs/reports/LATEST.md", "docs/reports/M8-docker.md", "docs/reports/M9-adoption-guide.md", "docs/requirements.md", "docs/roadmap.md", "docs/security-model.md", "docs/verification.md", "specs/003-docker-image/tasks.md", "specs/004-adoption-guide/plan.md", "specs/004-adoption-guide/spec.md", "specs/004-adoption-guide/tasks.md", "tests/framework/test_agents.py", "tests/framework/test_hook_registration.py", "tests/framework/test_mcp_policy.py", "tests/test_adoption_docs.py", "tests/test_claude_settings.py", "tests/test_links.py"]}

## Review: qa-engineer

- Packet: build/review/packet
- Coverage: complete
- Not reviewed: none
- Verdict: no-blocking-findings
- Findings: 0 critical, 0 high, 0 medium, 8 low, 2 info

### F-1: The MCP command check misses continued and prefixed commands

- Severity: low
- Category: tests
- Location: tests/framework/test_mcp_policy.py:86-92, tests/framework/test_mcp_policy.py:235-257
- Evidence: `re.findall(r"^\W*(claude .*--mcp-config.*)$", text, re.M)` needs `claude` as the first word and the option on the same line. A command split with a trailing backslash or backtick, or one that starts with an assignment such as `NAME=x claude --mcp-config other.json`, gives no problem. The document could then start another server, or omit `--strict-mcp-config`, while the test passes. The current command in docs/mcp.md is a single line and is checked correctly.
- Recommendation: Join continued lines before matching, and search for `claude` as a word anywhere in the lines of shell blocks. Add three cases to `test_document_problems_are_reported`: (1) `claude \` + newline + `  --mcp-config other.json`; (2) the same with a PowerShell backtick; (3) `NAME=x claude --mcp-config other.json`. Expected: a non-empty problem list each time.
- Verification: Verified

### F-2: A documented server without `type` counts as valid

- Severity: low
- Category: tests
- Location: tests/framework/test_mcp_policy.py:93-103, tests/framework/test_mcp_policy.py:230-232, tests/framework/test_mcp_policy.py:256-257
- Evidence: AC-3 asks for valid JSON blocks. `document_problems` allows the key `type` but never requires it or checks its value. The helper `json_block` builds a server with only `url`, and the "good" control expects no problem for it. A block in docs/mcp.md that loses `"type": "http"`, or says `"stdio"` next to a URL, would pass. The current block has the right type.
- Recommendation: Report a problem unless `server.get("type") == "http"`, and add `"type": "http"` to the default of `json_block`. Add the cases `json_block(type="stdio")`, `json_block(type="sse")` and a block without `type`. Expected: a problem for each, and none for the good block.
- Verification: Verified

### F-3: Unfilled placeholders, impossible dates and a second result pass the scenario check

- Severity: low
- Category: tests
- Location: tests/test_adoption_docs.py:22-26, tests/test_adoption_docs.py:216-221, tests/test_adoption_docs.py:251-264
- Evidence: The last field is only `.{5,}`, so `PASSED (2027-01-05, 2.1.353, <what you saw>)`, copied from the table in docs/verification.md, is accepted. Five spaces and the date `2027-02-31` are accepted too. Only the first `- Result:` line of a scenario is read, so a later `- Result: FAILED (...)` line is ignored. These results decide the M10 release. All 14 results are `NOT RUN` now.
- Recommendation: Require exactly one `- Result:` line, reject `<` and `>` in results, require a non-space character at the start of the text, and parse the date with `date.fromisoformat`. Add to `test_incomplete_results_are_reported`: `PASSED (2027-01-05, 2.1.353, <what you saw>)`, `PASSED (2027-02-31, 2.1.353, both files listed)` and `ACCEPTED LIMIT (<name>, 2027-01-05, <reason>)`. Add `test_second_result_is_reported`: V-1 with a PASSED line followed by a FAILED line. Expected: a problem each time.
- Verification: Verified

### F-4: Some valid link forms are skipped without a message

- Severity: low
- Category: tests
- Location: tests/test_links.py:13-15, tests/test_links.py:101-104
- Evidence: The target pattern `[^)>\s]+` stops at a space, so `[x](<missing file.md>)` does not match at all and is not reported. HTML links and images (`<a href="missing.md">`, `<img src="missing.png">`) and a reference `[x][undefined]` without a definition are not checked either. The docstring says relative links in all Markdown files are checked. A search of the packet's Markdown files for `<a `, `<img ` and `](<` found nothing, so no current link in the packet is hidden by these forms.
- Recommendation: Accept spaces inside `<...>` and check `href` and `src`, or name the unsupported forms in the docstring. Extend `test_other_link_forms_are_checked` with `[x](<missing file.md>)`, expected `["missing file.md"]`, and `<a href="missing.md">x</a>`, expected `["missing.md"]`.
- Verification: Verified

### F-5: The commands of the guide are not compared with its table

- Severity: low
- Category: tests
- Location: tests/test_adoption_docs.py:136-141, docs/customization.md:43, docs/customization.md:88, docs/customization.md:190
- Evidence: The tests check only the table. The `git rm` lists of steps 2 and 3 and the search pattern of step 7 are separate copies. If a demo test is added to the table but not to the `git rm` command, or a path in the command no longer exists, all tests pass and an adopter fails at that step. The search pattern can also drift from `IDENTITY`. Today the lists and the pattern agree; only the manual rehearsals protect this.
- Recommendation: Add `test_guide_commands_match_the_inventory`. Input: the paths of the step 2 demo `git rm` command, with `src/releasenote` read as `src/releasenote/*`. Expected: equal to the patterns of the row *Demo*. Every path in any `git rm` command must match a repository file, and the `git grep -E` pattern must equal `IDENTITY.pattern`. Control: a guide text with `tests/test_cli.py` removed from the command must be reported.
- Verification: Verified

### F-6: Table entries whose file no longer contains a name are not noticed

- Severity: low
- Category: tests
- Location: tests/test_adoption_docs.py:136-141, specs/004-adoption-guide/plan.md:119
- Evidence: The plan says the files with a name "equal the files covered by the guide's table". The test checks one direction fully. In the other direction it checks only that a pattern matches some file (`for n in files`), not one that contains a name. A stale entry, for example a file from which the name was removed, stays in the table with an instruction to edit it.
- Recommendation: Compare unused patterns with `files_with_identity(files)` instead of `files`, through a helper `unused_patterns(patterns, names)`. Add a control: patterns `["a.md", "b.md"]` and names `{"a.md"}`, expected `["b.md"]`. Whether every present entry passes this stricter check was not determined, because some listed files are not in the packet.
- Verification: Verified

### F-7: The stored M9 reviews need not cover the changed policy tests

- Severity: low
- Category: tests
- Location: tests/framework/test_agents.py:335-343, tests/framework/test_agents.py:363
- Evidence: `REVIEWED_CODE["004"]` contains the settings file and three new tests, but not `tests/framework/test_hook_registration.py` or `tests/test_claude_settings.py`, which record the approved permission change. `docs/verification.md`, `docs/security-model.md`, `CONTRIBUTING.md`, `README.md` and the ADR are missing too. A review of a packet without these files would satisfy the AC-11 test. The current packet does contain them.
- Recommendation: Add at least the two settings tests, `docs/security-model.md`, `docs/verification.md` and `docs/adr/0016-optional-mcp-policy.md` to the set. Expected: `test_spec_review_reports[...-004]` fails for a manifest without one of them and passes for the manifest of this packet.
- Verification: Verified

### F-8: Three manual scenarios leave steps open that decide the result

- Severity: low
- Category: tests
- Location: docs/verification.md:62-63, docs/verification.md:86-87, docs/verification.md:134-135
- Evidence: V-5 asks for "a path that contains a link followed by `..`" but does not say how to create the link or give a path; docs/security-model.md explains that Windows and POSIX treat this case differently, and V-6 repeats it on Linux. V-8 requires that the review "changes no file" without a way to observe it. V-14 does not name the tool: if Claude writes with a script, no prompt is expected by the documented limit, yet the criterion would fail.
- Recommendation: V-5: give the commands for a directory link (a junction on Windows, `ln -s` on Linux) to a folder with a different parent, and the exact path to read. V-8: compare `git status --porcelain` before and after; expected: identical output. V-14: confirm first that `.mcp.json` does not exist, ask for the Write tool by name, use a fresh session per mode, and record the tool that asked.
- Verification: Verified

### F-9: No test connects the release rule with the recorded results

- Severity: info
- Category: tests
- Location: docs/roadmap.md:218-221, docs/verification.md:19, tests/test_adoption_docs.py:225-226
- Evidence: AC-9 and AC-14 require M10 entries in the roadmap. They exist, but no test reads them. The scenario test accepts `NOT RUN` and `FAILED`, which is right for M9, so nothing automated will block a release with open results.
- Recommendation: Optional now: `test_roadmap_requires_scenario_results_and_time_decision`, input: the section "M10 Release v1.0.0"; expected: it contains `V-1 to V-14`, `ACCEPTED LIMIT` and `NFR-07`. For M10, plan `test_release_has_no_open_scenario`; expected: no result is `NOT RUN` or starts with `FAILED`.
- Verification: Verified

### F-10: No existing test or threshold in the diff was weakened

- Severity: info
- Category: tests
- Location: tests/framework/test_hook_registration.py:27-30, tests/test_claude_settings.py:121, tests/framework/test_agents.py:318-344
- Evidence: The diff of the three existing test files only adds the approved rule, one parametrised case and the entries for Spec 004, and rewords a docstring. The M3 hash is unchanged, and the hash test requires the new rule exactly once. The new tests use no network, clock or randomness. They read the Git file list, so untracked local files can change a result; this is documented and intended. The tests were read, not run.
- Recommendation: No change needed.
- Verification: Verified
