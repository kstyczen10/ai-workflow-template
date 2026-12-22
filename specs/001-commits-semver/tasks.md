# Tasks 001: Conventional Commits parsing and Semantic Versioning

- Status: Done
- Feature: 001-commits-semver
- Plan: [plan.md](plan.md)

## Tasks

Each implementation task writes its tests first (they must fail), then the code,
then runs the quality gate. Tests name the acceptance criteria they cover.

- [x] T-1 (REQ-14, AC-17): After H2, set ADR-0013 to `Accepted` with the human's approval, and link it from `docs/architecture.md` together with the planned `releasenote` module layout.
- [x] T-2 (REQ-12, AC-15): Create `src/releasenote/commits.py` with `CommitError` and the character check; tests for each rejected code point in the header, body and footer, and for accepted tab and emoji.
- [x] T-3 (REQ-1, REQ-10, AC-1, AC-13): Add `Commit`, `Footer` and header parsing (anchored regular expression, lower-case type, line-ending normalisation, trimming of surrounding blank lines); tests for AC-1 and AC-13.
- [x] T-4 (REQ-4, AC-2): Add the failure classifier, so each `CommitError` names the failed rule; tests for every message of AC-2, checking the reason text.
- [x] T-5 (REQ-11, AC-14): Enforce the blank line after the header, with whitespace-only lines counted as blank and several blank lines accepted; tests for AC-14.
- [x] T-6 (REQ-2, AC-3, AC-4): Parse the body and footers (footer section start, `: ` and ` #` separators, multi-line values); tests for AC-3 and AC-4.
- [x] T-7 (REQ-3, AC-5): Detect breaking changes (`!`, upper-case `BREAKING CHANGE: ` or `BREAKING-CHANGE: `) and set `breaking_description`; tests for AC-5.
- [x] T-8 (REQ-5, AC-6): Add `BumpLevel`, `Analysis` and `analyze` (invalid messages listed by index with reason; maximum level); tests for AC-6, including every permutation.
- [x] T-9 (REQ-6, AC-7, AC-8): Create `src/releasenote/version.py` with `Version`, `VersionError`, `parse_version` (ASCII-only SemVer 2.0.0 grammar) and `str()`; tests for AC-7 and AC-8.
- [x] T-10 (REQ-13, AC-16): Add `MAX_COMPONENT` (999999999) and `MAX_LENGTH` (256), checked before any integer conversion; tests for the parsing limits of AC-16.
- [x] T-11 (REQ-7, REQ-13, AC-9, AC-16): Add `next_version` (unknown levels and out-of-range directly built versions refused; `NONE` gives `None` for any valid version; pre-release or build base refused for release bumps; `0.y.z` policy; overflow check); tests for AC-9 and the increment limits of AC-16.
- [x] T-12 (REQ-4, REQ-8, AC-10): Add robustness tests with generated long and pathological inputs for both modules (documented errors only, no timing assertions).
- [x] T-13 (REQ-8, AC-11): Add `tests/test_purity.py` (AST import allowlist and denylist, `dependencies == []`, frozen results).
- [x] T-14 (REQ-9, AC-12): Create `scripts/check_coverage.py` (standard library only; separate line and branch thresholds, default 90; exit 2 for a missing or malformed report) and `tests/framework/test_check_coverage.py`.
- [x] T-15 (REQ-9, AC-12): Wire the check: add `--cov-report=json:build/coverage.json` to `addopts` in `pyproject.toml`; add a CI step after pytest in every test job; update the `AGENTS.md` command table and coverage rule, and `docs/quality-gates.md`. These files ask for permission; edit them with the Edit tool. The H2 approval covers only these listed edits; any other change to these files needs new approval.
- [x] T-16 (REQ-8, REQ-9, AC-11, AC-12): Run all gates on Python 3.12 and 3.13, the coverage check, pre-commit, the settings schema and the link check. Run the mutation checks listed in the plan and record the results.
- [x] T-17 (REQ-15, AC-18): Build the review packet. After substantive fixes, rebuild it and repeat the affected reviews. Run `code-reviewer`, `security-reviewer` and `qa-engineer` explicitly. Validate, sanitise and store the three reports in `docs/reports/M7-reviews/`, and add the report test to `tests/framework/test_agents.py`. Fix every critical or high finding, or record the human's decision, then rerun the gates.
- [x] T-18 (REQ-16, AC-19): Write `docs/reports/M7-spec001-progress.md`; update `LATEST.md` and the roadmap; set `tasks.md` to `Done` when every task is checked. Ask for H3 (commit, push, pull request).

## Quality gate

Run after every task, from `AGENTS.md`:

- `uv run --locked ruff check`
- `uv run --locked ruff format --check`
- `uv run --locked pytest`

## Progress log

- 2026-12-22: Spec 001 approved (H1). Plan, tasks and ADR-0013 drafted for H2. No code written yet.
- 2026-12-22: H2 approved, with clarifications applied to the spec, plan and ADR-0013. Starting T-1.
- 2026-12-22: T-1 to T-16 done: `commits.py`, `version.py`, `scripts/check_coverage.py`, their tests and the coverage wiring. Gates passed on Python 3.12 and 3.13 (913 tests, line and branch coverage 100%); 35 of 36 mutants caught, 1 equivalent.
- 2026-12-22: T-17 review round 1 (all three subagents, complete packet): QA blocking (a scope containing `:` was rejected); fixed with tests, together with the other round-1 findings.
- 2026-12-22: T-17 review round 2: no blocking findings; the low and medium findings fixed (oversized coverage counts, parentheses in descriptions, plan corrections, `next_version` input check). Round 3 to confirm.
- 2026-12-22: T-17 review round 3: no blocking findings from any reviewer; reports stored in `docs/reports/M7-reviews/`. Round-3 findings fixed afterwards (checker percent range, documents, tests). Final gates: 999 tests on 3.12 and 3.13, line and branch coverage 100%, 51 of 52 mutants caught (1 equivalent).
- 2026-12-22: T-18 done: `docs/reports/M7-spec001-progress.md`, `LATEST.md`, roadmap. Stopped at H3 (commit, push, pull request not approved yet).
- 2026-12-22: Before H3 the human kept the strict breaking-change detection (ADR-0013 item 6), approved the REQ-3 amendment and asked for a targeted fourth review of the changes made after round 3. REQ-3, AC-5 and plan step 5 amended, three tests added; no parser change.
- 2026-12-22: T-17 review round 4 (targeted, fresh complete packet, all three subagents): no blocking findings; reports stored. Test gaps and documentation findings fixed, REQ-3 wording on other spellings corrected; no code change. Two wording proposals (REQ-7/REQ-13, ADR-0013 item 6) left for the human. H3 approved on condition that review and gates pass.
- 2026-12-22: Pull request #9 merged by the human as `aab3335`; CI run 51122696997 on `main` passed 6/6. Wording of REQ-7, REQ-13, AC-16 and ADR-0013 item 6 clarified afterwards; no code change.

## Approval

- Approved by Krystian Styczeń, 2026-12-22: "I approve H2, the Spec 001 implementation plan and ADR-0013." Clarifications in the same message: full-string matching for version validation, including rejection of trailing newlines; the coverage checker rejects malformed, inconsistent or missing coverage data; empty breaking-change descriptions and malformed footer tokens clarified and tested; review packet rebuilt and relevant reviews repeated after substantive fixes.
