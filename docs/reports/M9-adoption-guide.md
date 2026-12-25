# Milestone Report: M9 Optional MCP and Adoption Guide

## 1. Summary

| Field | Value |
|---|---|
| Milestone | M9 Optional MCP and adoption guide |
| Date | 2026-12-24 |
| Status | Complete; merged by the human on 2026-12-25 (pull request [#12](https://github.com/kstyczen10/ai-workflow-template/pull/12), squash `208e64c`) |
| Branch | `docs/adoption-guide` (merged) |
| Reviewer | Three subagents; independent review of the pull request (two medium findings, both resolved); merged by the human |

The template now has an adoption guide, `CONTRIBUTING.md`, a new README with a quick start of three
commands, and a list of the 14 manual scenarios for M10. MCP is documented with one inactive example. No
MCP server is configured, and none was contacted. The local steps of the guide were followed in scratch copies for two complete paths, with the check of every step.

## 2. Objectives and scope

- Objective: other people can adapt and use the template ([Spec 004](../../specs/004-adoption-guide/spec.md), FR-08 to FR-10).
- In scope: MCP example and policy, one stricter permission rule, guide, README, contribution rules, manual scenarios, time targets, tests for these documents.
- Out of scope: a live MCP connection, changes to `src/`, CI, hooks, agents, skills or dependencies, M10.

## 3. Completed tasks

- [x] T-1 to T-16 of [Spec 004](../../specs/004-adoption-guide/tasks.md).
- [x] The additional requirements of H1 and the clarifications of H2; see the approval records of the spec and the [plan](../../specs/004-adoption-guide/plan.md).

## 4. Files

| Change | Path | Purpose |
|---|---|---|
| Created | `.mcp.example.json` | Inactive example, Microsoft Learn |
| Created | `docs/mcp.md`, `docs/adr/0016-optional-mcp-policy.md` | Data, trust, terms, use; decision |
| Created | `docs/customization.md` | Adoption guide in nine steps |
| Created | `CONTRIBUTING.md` | Contribution rules |
| Created | `docs/verification.md` | Scenarios V-1 to V-14, all `NOT RUN` |
| Created | `tests/framework/test_mcp_policy.py`, `tests/test_adoption_docs.py`, `tests/test_links.py` | Checks for the above, with failing controls |
| Created | `specs/004-adoption-guide/`, this report, `docs/reports/M9-reviews/` | Spec, plan, tasks, records |
| Modified | `.claude/settings.json` | One line: `Edit(.mcp.json)` in `ask` |
| Modified | `tests/framework/test_hook_registration.py`, `tests/test_claude_settings.py` | The approved rule; the M3 hash is unchanged |
| Modified | `tests/framework/test_agents.py` | Checks the stored M9 reviews |
| Modified | `README.md`, `AGENTS.md`, `CLAUDE.md`, `docs/architecture.md`, `docs/quality-gates.md`, `docs/requirements.md`, `docs/roadmap.md`, `docs/security-model.md`, `docs/reports/LATEST.md` | Index, links, limits, time targets, status |
| Modified | `docs/reports/M8-docker.md`, `specs/003-docker-image/tasks.md` | Record of the M8 merge |

Unchanged [Verified with `git diff main`]: `src/`, `scripts/`, `pyproject.toml`, `uv.lock`, `.github/`,
`.claude/hooks/`, `.claude/agents/`, `.claude/skills/`, `.claude/review/`, `.pre-commit-config.yaml`.

## 5. Decisions

| Decision | Rationale | Alternatives | Record |
|---|---|---|---|
| MCP optional, inactive example, one-session start | Nobody gets a server by opening the project | Placeholder address, GitHub's server | [ADR-0016](../adr/0016-optional-mcp-policy.md) |
| `Edit(.mcp.json)` in `ask` | One more layer; not a guarantee | No rule, `deny` | ADR-0016 |
| Guide instead of a rename script | A script needs its own tests and hides decisions | Script | Spec, Q-4 |
| `tests/test_links.py` as a separate test | Adopters delete the test of the guide early but need the link check | One file | This report |
| MCP rules in the project settings fail existing tests; the guide names those tests | The reviewed tests stay as they are | Loosen the pattern `RULE` | This report |

## 6. Commands executed

| Command | Result | Status |
|---|---|---|
| `claude mcp get microsoft-learn` in a clean copy with an empty configuration | Not found, exit 1 | [Verified] |
| The same with `https://mcp.invalid/mcp` in `.mcp.json` (control) | "Pending approval", no connection | [Verified] |
| README quick start, empty `uv` cache, published revision `3c4098b` (**without** M9) | Exit 0, 107 s, 1308 passed, 7 skipped (an earlier run: 120 s) | [Verified] |
| README quick start, empty `uv` cache, **local snapshot** with M9 | Exit 0, 109 s, 1430 passed, 7 skipped | [Verified] |
| `.claude/review/build_packet.py` with the four files approved at H2 (`.claude/settings.json`, `AGENTS.md`, `CLAUDE.md`, `docs/security-model.md`) | Complete, nothing excluded; `.mcp.example.json`, also approved, needed no exception | [Verified] |

`claude mcp list` was not used, because it contacts the servers that it lists. Nothing was committed or pushed before H3.

## 7. Tests and quality checks

| Check | Environment | Result | Status |
|---|---|---|---|
| `pytest` | Windows, Python 3.12 and 3.13 | 1430 passed, 7 skipped on each (6 Linux-only, 1 for the container tests) | [Verified] |
| Coverage of `src/releasenote` | both | 100% lines, 100% branches | [Verified] |
| Ruff, format, lockfile, pre-commit, workflow and settings schemas | Windows | passed | [Verified] |
| All 7 required CI jobs at `cf6b4b0` | GitHub Actions, run [51567156410](https://github.com/kstyczen10/ai-workflow-template/actions/runs/51567156410) | 7 of 7 passed in 155 s | [Verified] |

### CI results [Verified]

Run 51567156410 for pull request #12, commit `cf6b4b0`, 2026-12-24:

| Job | Result |
|---|---|
| Lint, format and hygiene | passed |
| Secret scan (full history) | passed |
| Test, Ubuntu, Python 3.12 and 3.13 | 1432 passed, 5 skipped on each (4 Windows-only, 1 for the container tests); coverage 100% lines and branches |
| Test, Windows, Python 3.12 and 3.13 | 1430 passed, 7 skipped on each; coverage 100% lines and branches |
| Docker image (build and test) | 50 container tests passed, none skipped |

The commit that adds this record changes only documents. Its CI run 51568459428 at `0181d93` passed 7 of 7 jobs [Verified].
After the report was written [Verified]:

| CI run | Commit | Result |
|---|---|---|
| [51699813505](https://github.com/kstyczen10/ai-workflow-template/actions/runs/51699813505) | `0945c58`, the reviewed head | 7 of 7 passed; Ubuntu 1432 passed, 5 skipped; Windows 1430 passed, 7 skipped; coverage 100%; 50 container tests; 108 s |
| [51705223590](https://github.com/kstyczen10/ai-workflow-template/actions/runs/51705223590) | `208e64c` on `main` | 7 of 7 passed, same test counts; 112 s |

### Test first

17 new tests failed for the missing files and 2 settings tests for the missing rule before the implementation [Verified].

### Scope of the rule `Edit(.mcp.json)`

One run each on Windows in `acceptEdits` mode, Claude Code 2.1.353, no MCP server loaded [Verified]:

| Way of writing | Rule alone (other file name) | Final settings (`.mcp.json`) |
|---|---|---|
| Write tool | stopped | stopped |
| Redirect, `tee`, `cp` | not stopped | stopped by Claude Code's own protection of this file |
| Python script | not stopped | **not stopped** |

A test finds the file afterwards. It does not prevent the write.

### Rehearsals of the guide

A replaces the demo and drops Docker, B renames the package and keeps Docker, C renames and drops Docker (steps 1 to 3 only).

Rehearsal 4, on the completed implementation after the last review fix, Python 3.12 unless named [Verified]:

| Check | A | B | C |
|---|---|---|---|
| Step 1: all tests | 1430 passed | 1430 passed | 1430 passed |
| Step 2: lockfile and smoke test | passed | passed | passed |
| Step 3: tests without the link test | 750 passed | 1365 passed | 1340 passed |
| Step 4: all tests, with the link test | 756 passed | 1386 passed | not run |
| Step 5: tests of the agent rules | 65 passed | 80 passed | not run |
| Step 6: tests of settings and framework | 725 passed, with the example rule added | 740 passed | not run |
| Step 7: full gate, also on Python 3.13; settings schema; coverage | passed; 756 tests; 100% | passed; 1386 tests; 100% | not run |

No check failed; a few tests are skipped as in the template (Linux only, container, no stored reviews). The search of step 7 found only
example text, history and links to ADR files. The commands came from the guide's own text; the manual edits were made by a script.

The image of B was not built (no Docker): NOT VERIFIED. Step 8 needs GitHub settings and was not rehearsed.

### Rehearsals after the pull request review

The review of `cf6b4b0` found that the guide asked for commits while a gate was known to fail, and that a kept report links to the removed
`docs/docker.md`. After the fixes, five paths were followed from step 1 to the commit in step 7, on 2026-12-24 and 2026-12-25 [Verified]:

| Path | Demo | Docker | History | Link reported in step 4 | Replacement | Tests in step 7 |
|---|---|---|---|---|---|---|
| A | replaced | dropped | deleted | none | not needed | 756 passed |
| B | renamed | kept | kept | none | not needed | 1386 passed |
| C | renamed | dropped | kept | `M8-docker.md` to `../docker.md` | link to the template's commit | 1361 passed |
| D | replaced | dropped | kept | `M8-docker.md` to `../docker.md` | plain text | 771 passed |
| E | renamed | kept | deleted | `docker.md` to `reports/M8-docker.md` | link to the template's commit | 1371 passed |

In each path nothing was committed before the full gate had passed on Python 3.12 and 3.13; then one commit was made through the installed hook.
The links to the template's commit were checked for their form, not opened; the form works on GitHub for `3c4098b`.

**Tests with a time limit failed under load.** With five, three or two copies at the same time, single runs failed only in tests that limit a hook to 2 s or
an analysis to 0.5 s. The hooks and these tests are the same as on `main`. In the last round this happened in step 4 of A and D, whose later full
gates passed, and in the Python 3.13 run of B, C and E. Those three runs were repeated one at a time and passed. No limit was changed.

### Time targets (NFR-07)

The local gate misses its target: `pytest` took 122 s against 30 s. Hooks (0.17 to 0.25 s) and CI (278 s on `main`) meet theirs. No test or
threshold was removed. Details are in [quality-gates.md](../quality-gates.md#time-targets-nfr-07); the decision belongs to M10.
It was taken in [ADR-0017](../adr/0017-local-gate-time-target.md).

### Reviews

Counts are critical/high/medium/low/info. Every packet was complete.

| Round | code-reviewer | security-reviewer | qa-engineer |
|---|---|---|---|
| 1 | 0/1/2/8/1 | 0/0/1/6/1 | 0/1/3/9/1 |
| 2 | 0/0/1/6/1 | 0/0/0/3/2 | 0/0/0/9/2 |
| 3 | 0/0/0/4/2 | 0/0/0/4/1 | 0/0/0/8/2 |

The high finding of round 1 was the same in two reviews: the checks of steps 3 and 4 of the guide could not pass, because the
guide's own test was deleted too late. Rehearsals 1 and 2 had run only the final gate and missed it. Round 3
read the state after all fixes of round 2 and a draft of this report. Its findings were low or informational and were fixed in
documents and tests, without a further round. The permission rule, the example and the application did not change after round 1.

Not changed on purpose: HTML links and references without a definition are not checked (none exist; the test says so); a table entry of the guide
may name a file that currently has no name to change, because `LATEST.md` changes with every milestone; the test that blocks a release with open
scenarios belongs to M10. While fixing V-5, its criterion turned out to be wrong for Windows and was corrected from the existing hook tests.

The reports of round 3 are in [M9-reviews/](M9-reviews/).

### Sources

Read on 2026-12-24, Claude Code 2.1.353: code.claude.com/docs/en `mcp`, `settings-reference`, `permissions`, `permission-modes`, `security`,
`data-usage`, `cli-reference`; learn.microsoft.com MCP overview, developer reference, FAQ and Terms of Use;
github.com/github/github-mcp-server.

## 8. Security considerations

- The only permission change is stricter. All earlier rules, hooks and approval points are unchanged.
- MCP tools are not seen by the hooks or by shell rules. Arguments leave the machine, results go to the model provider. This is known gap 16 of the [security model](../security-model.md#known-gaps).
- The terms of the example server limit it to personal and non-commercial use "unless otherwise specified", while its FAQ allows use in agents. [mcp.md](../mcp.md#terms-of-the-example-server) says to check this before commercial use.
- No credentials were used. Example values are variable names or dummies.

## 9. Errors and fixes

| Error | Cause | Fix |
|---|---|---|
| Guide could not be followed at steps 3 and 4 | Guide test deleted in step 7 | Deleted at the start of step 2; the rehearsals now run every check |
| First rehearsal found missing instructions | ADR links, container parts, scenarios and guide links were not named | Added to the guide |
| Recommended MCP rules failed the settings tests | Pattern for rule names; hash of the policy | Affected tests measured and listed in [mcp.md](../mcp.md#permission-rules-for-mcp-tools) |
| Guide asked for a commit after each step (review of the pull request) | Checks of steps 2 to 6 were treated like the full gate | They are checkpoints; changes are staged, and one commit follows the full gate in step 7 |
| Kept history failed the link test without Docker (review of the pull request) | Only the path that deletes the history had been rehearsed with Docker dropped | Step 4 explains the replacement for both choices; paths C, D and E rehearsed |
| Commit refused after the full gate, `.venv` damaged (found by the first repeat) | The tests on Python 3.13 switch `.venv`; on Windows the hook cannot replace the environment it runs from | `uv sync --locked` before the commit, in the guide and in [quality-gates.md](../quality-gates.md) |
| Scenario test would have failed once M10 fills in results | Controls assumed `NOT RUN` | Controls set their own results |

## 10. Deviations from the specification

- `tests/test_links.py` and rehearsal C were added after round 1. The risk row on MCP calls and the command in Q-2 were corrected; the spec records this.

## 11. Known limitations and technical debt

**NOT VERIFIED:**

- Any connection to the example server, and the prompts for its tools (V-12).
- The quick start and the guide with the published revision that contains M9, and by a second person (V-13).
- All other manual scenarios: V-1 to V-14 in [verification.md](../verification.md). All are `NOT RUN`.
- The image of a renamed project; adoption on Linux or macOS; the path "replace the demo and keep Docker"; step 8 of the guide (GitHub settings).
- What Microsoft Learn stores about requests; the pages that were read do not say.

Limitations:

- No subagent round was run after the fixes of the pull request review; they change only documents.
- Tests with a time limit can fail on a busy computer. This belongs to the NFR-07 decision in M10.
- Tests check links, names, commands and forms. Whether the text is clear and complete is a matter of review.
- The list of credential variables in `mcp.md` is a selection from the official page and can become outdated.

## 12. Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| MCP configuration format verified against official documentation | Met; connection NOT VERIFIED | Sources above, AC-1 |
| No MCP server is active by default | Met | `test_mcp_policy.py`, `claude mcp get`, AC-2 |
| Guide covers renaming, removing the demo and permissions | Met | Rehearsals A to E, AC-4 to AC-6 |
| Quick start runs tests on a clean clone in at most three commands | Met for a local snapshot; published revision with M9 pending | Section 6, AC-8 |
| Spec 004: AC-3, AC-7, AC-9, AC-12, AC-14 | Met | `test_mcp_policy.py`, `test_links.py`, `test_adoption_docs.py`, reviews |
| Spec 004: AC-10 | Met | Sections 4 and 7, CI run 51567156410 |
| Spec 004: AC-11 | Met | [M9-reviews/](M9-reviews/), ADR-0016 accepted, this report |
| Spec 004: AC-13 | Met | Hash test, table in section 7, security model |

## 13. Git status

| Field | Value |
|---|---|
| Branch | `docs/adoption-guide` |
| Base | `main` at `3c4098b` |
| Commits in this milestone | `cf6b4b0` (implementation), `0181d93` (record), `0945c58` (review fixes); squashed as `208e64c` |
| Working tree | clean at the merge; the merged tree is identical to `0945c58` |
| Pushed | yes; pull request [#12](https://github.com/kstyczen10/ai-workflow-template/pull/12), merged 2026-12-25T01:54:45Z by the human |

## 14. Recommended next steps

1. M10: the scenarios V-1 to V-14 and the release, see the [M10 report](M10-release.md).

"Template repository" is on [Verified: read on 2026-12-25].

## 15. Items requiring human approval

- [x] H1: Spec 004 (2026-12-24).
- [x] H2: plan, tasks, ADR-0016, P-1 to P-4, and the listed files for the review packet (2026-12-24).
- [x] H3: commit, push and pull request #12 (2026-12-24).
- [x] H4: independent review and merge of the pull request (human, 2026-12-25).
