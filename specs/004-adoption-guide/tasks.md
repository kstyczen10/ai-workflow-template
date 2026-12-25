# Tasks 004: Optional MCP example and adoption guide

- Status: Done
- Feature: 004-adoption-guide
- Plan: [plan.md](plan.md)

## Tasks

Tests come first. No task connects to an MCP server. Nothing is committed before H3.

- [x] T-1 (REQ-11, AC-11): After H2, record the approval, set ADR-0016 to `Accepted`, and enter the decisions P-1 to P-4.
- [x] T-2 (REQ-1, REQ-2, REQ-3, REQ-12, REQ-13, AC-1, AC-2, AC-3, AC-12, AC-13): Write `tests/framework/test_mcp_policy.py` and extend the two settings tests. They must fail for the missing files and the missing rule.
- [x] T-3 (REQ-1, REQ-13, AC-1, AC-13): Create `.mcp.example.json` and add `Edit(.mcp.json)` to `ask`. Confirm that the M3 hash is unchanged.
- [x] T-4 (REQ-3, REQ-12, AC-3, AC-12): Write `docs/mcp.md`, with data and trust boundaries before the first command.
- [x] T-5 (REQ-2, REQ-13, AC-2, AC-13): Run the checks without a connection: `claude mcp get` in a clean clone and in the control copy; the scope of the rule with the final settings. Write the limits into `docs/security-model.md`.
- [x] T-6 (REQ-5, REQ-7, REQ-8, REQ-9, REQ-14, AC-5, AC-7, AC-8, AC-9, AC-14): Write `tests/test_adoption_docs.py`. It must fail for the missing documents.
- [x] T-7 (REQ-4, REQ-5, REQ-6, AC-5, AC-6): Write `docs/customization.md`.
- [x] T-8 (REQ-4, REQ-5, REQ-6, AC-4, AC-5, AC-6): Rehearsal A in a scratch copy: replace the demo, drop Docker, add the example rule, run all gates. Correct the guide and repeat from the start until no step is missing.
- [x] T-9 (REQ-4, AC-4): Rehearsal B in a scratch copy: rename the package, keep Docker, run all gates.
- [x] T-10 (REQ-7, AC-7): Write `CONTRIBUTING.md`.
- [x] T-11 (REQ-9, AC-9): Write `docs/verification.md` with V-1 to V-14 and add the M10 criteria to the roadmap.
- [x] T-12 (REQ-14, AC-14): Measure the slowest tests and write the time targets into `docs/quality-gates.md`. Change no test or threshold.
- [x] T-13 (REQ-8, AC-8): Write the final README. Run its quick start in an empty folder with an empty uv cache and record the time, separately for a local snapshot and for the published revision.
- [x] T-14 (REQ-10, AC-10): Update `AGENTS.md`, `CLAUDE.md`, architecture and requirements. Search all documents for contradicting statements. Run all gates on Python 3.12 and 3.13.
- [x] T-15 (REQ-4, REQ-11, AC-4, AC-11): Build the review packet with the approved files and run the three subagents. Fix the findings, repeat after substantive fixes, store the reports and extend their test. Then repeat both rehearsals from the start on the completed implementation.
- [x] T-16 (REQ-10, REQ-11, AC-10, AC-11): Write the M9 report, `LATEST.md` and the roadmap, with everything NOT VERIFIED. Ask for H3 (commit, push, pull request). CI, independent review and merge follow (H4).

## Quality gate

Run after every task, from `AGENTS.md`:

- `uv run --locked ruff check`
- `uv run --locked ruff format --check`
- `uv run --locked pytest`

## Progress log

- 2026-12-24: Spec 004 approved (H1) with additional requirements, which are now in the spec. Official MCP, permission and data pages read. Scope of the `.mcp.json` rule measured with a stand-in file name and no MCP server (ADR-0016). Plan, tasks and ADR-0016 drafted for H2. Nothing is implemented.
- 2026-12-24: H2 approved with clarifications, entered in the spec, plan and ADR-0016. T-1 done.
- 2026-12-24: T-2 and T-6: 17 of the new tests failed for the missing files, 2 settings tests for the missing rule. T-3 and T-4 done; the M3 hash is unchanged.
- 2026-12-24: T-5 without a connection: `claude mcp get microsoft-learn` finds nothing in a clean copy with an empty configuration; the control with `https://mcp.invalid/mcp` is "Pending approval". Scope of the rule with the final settings: file tools and simple shell writes are stopped, a Python script is not.
- 2026-12-24: T-7 to T-9: first rehearsal of both paths found gaps in the guide (links to ADR files, container section, scenarios that link to the guide, pre-commit corrections) and a lint error in a new test. After corrections, all gates pass in both copies.
- 2026-12-24: T-10 to T-14 done. Quick start with an empty uv cache: 120 s for the published revision `3c4098b` (without M9), 116 s for a local snapshot with M9.
- 2026-12-24: T-15, review round 1 (complete packet): code-reviewer 1 high, 2 medium, 8 low, 1 info; security-reviewer 1 medium, 6 low, 1 info; qa-engineer 1 high, 3 medium, 9 low, 1 info. The high finding was the same: the checks of steps 3 and 4 of the guide could not pass, because the test of the guide was deleted too late. The first rehearsals had run only the final gate. All findings were fixed; `tests/test_links.py` was added. Rehearsal 3 ran the check of every local step for A and B, and of steps 1 to 3 for a third path (rename and drop Docker): all passed. Step 8 and the image of B are NOT VERIFIED.
- 2026-12-24: T-15, review round 2: no blocking finding (1 medium, 18 low, 5 info over the three reviews). All fixed. The medium finding: MCP rules in the project settings fail existing tests; `docs/mcp.md` now lists them. T-16: report and status written.
- 2026-12-24: T-15, review round 3 on the state after these fixes: 16 low and 5 info findings, none blocking. Fixed except three small ones that the report names. Reports stored.
- 2026-12-24: T-15 and T-16 done. Rehearsal 4 on the completed implementation: every check passed. Quick start with an empty cache: 107 s (published `3c4098b`, without M9) and 109 s (local snapshot with M9). All gates pass on Python 3.12 and 3.13. Waiting for H3.
- 2026-12-24: H3 approved: commit, push of `docs/adoption-guide` and pull request. No merge, no release, no M10.
- 2026-12-24: Pull request #12 opened. CI run 51567156410 at `cf6b4b0` passed 7/7. Waiting for H4 (independent review and merge by the human).
- 2026-12-25: Independent review of pull request #12: two medium findings on the guide. Fixed: no commit before the full gate; replacement for links to removed files in both history choices. The repeated rehearsal also found that the commit hook fails on Windows after the Python 3.13 tests; `uv sync --locked` was added. Five paths rehearsed up to the commit. Commit and push of the fixes approved. Waiting for CI and H4.

## Approval

- Approved by Krystian Styczeń, 2026-12-24: H2, together with the plan; see its approval record.
