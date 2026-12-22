# Progress Report: M7 Spec 001 Conventional Commits parsing and SemVer

This is the Spec 001 progress report (REQ-16, approved clarification of 2026-12-22).
The final M7 milestone report follows after Spec 002.

## 1. Summary

| Field | Value |
|---|---|
| Milestone | M7 Demo application `releasenote`, Spec 001 |
| Date | 2026-12-22 |
| Status | Complete; merged by the human on 2026-12-22 (pull request #9, squash `aab3335`) |
| Branch | `feat/commits-semver`, merged into `main` |
| Reviewer | Independent review recorded on pull request #9 (no merge-blocking findings); merged by the human |

Spec 001 is implemented in `src/releasenote/commits.py` (Conventional Commits 1.0.0
parsing and the release level) and `src/releasenote/version.py` (SemVer 2.0.0 parsing
and the next version). It uses the standard library only, with pure functions [Verified].
`scripts/check_coverage.py` enforces line and branch coverage of at least 90% each, now
also in CI [Verified]. All gates pass on Python 3.12 and 3.13: 1007
tests, line and branch coverage of `releasenote` 100%. 55 of 56 mutants are caught; the
one survivor is equivalent [Verified]. All three reviewer subagents reviewed four rounds
of complete packets. Round 1 had one blocking finding, fixed. Rounds 2 to 4 had no
blocking findings [Verified].

## 2. Objectives and scope

- Objective: implement Spec 001 (`specs/001-commits-semver/`) as approved at H1 and H2,
  with the H2 clarifications: full-string version matching (trailing newlines rejected),
  a coverage checker that rejects missing, malformed and inconsistent data, defined
  handling of empty breaking descriptions and malformed footer tokens, and repeated
  reviews after substantive fixes.
- In scope: T-1 to T-18 of `tasks.md`; the approved coverage wiring in CI,
  `pyproject.toml` and `AGENTS.md`.
- Out of scope: Spec 002 (Markdown changelog and CLI), M8 and merge.

## 3. Completed tasks

- [x] T-1 ADR-0013 accepted; architecture section "Demo application `releasenote`".
- [x] T-2 to T-8 `commits.py`: character policy, header, failure reasons, body separator,
  body and footers, breaking changes, `analyze` (tests first; they failed at collection
  before the module existed [Verified]).
- [x] T-9 to T-11 `version.py`: `parse_version`, numeric and length limits, `next_version`.
- [x] T-12 robustness tests; T-13 purity tests (AST allowlist).
- [x] T-14 `scripts/check_coverage.py` with tests; T-15 wiring (Edit tool for the
  protected files; the permission prompts were answered by the human).
- [x] T-16 gates and mutation checks on Python 3.12 and 3.13.
- [x] T-17 four review rounds (the fourth targeted at the changes after round 3); reports stored in `docs/reports/M7-reviews/`.
- [x] T-18 this report, `LATEST.md`, roadmap, `tasks.md`.

The `write-spec` and `write-adr` skills are manual-only (`disable-model-invocation`);
the agent followed their procedures by hand during planning.

## 4. Files

| Change | Path | Purpose |
|---|---|---|
| Created | `src/releasenote/commits.py` | `parse_commit`, `analyze`, `Commit`, `Footer`, `Analysis`, `BumpLevel`, `CommitError` |
| Created | `src/releasenote/version.py` | `parse_version`, `next_version`, `Version`, `VersionError`, `MAX_COMPONENT`, `MAX_LENGTH` |
| Created | `scripts/check_coverage.py` | separate line and branch coverage gate (exit 0/1/2) |
| Created | `tests/test_commits.py`, `tests/test_version.py`, `tests/test_purity.py` | AC-1 to AC-11, AC-13 to AC-16 |
| Created | `tests/framework/test_check_coverage.py` | AC-12 |
| Modified | `tests/framework/test_agents.py` | `test_m7_review_reports` (AC-18) |
| Created | `docs/adr/0013-releasenote-version-and-parsing-policy.md` | [App] decisions, Accepted |
| Created | `specs/001-commits-semver/{spec,plan,tasks}.md` | Spec 001 (H1, H2) |
| Created | `docs/reports/M7-reviews/001-{code-reviewer,security-reviewer,qa-engineer}.md` | final-round review reports |
| Created | `docs/reports/M7-spec001-progress.md` | this report |
| Modified | `pyproject.toml` | `--cov-report=json:build/coverage.json` in `addopts` (approved) |
| Modified | `.github/workflows/ci.yml` | step "Check line and branch coverage separately" in the test job (approved) |
| Modified | `AGENTS.md` | coverage command row and the separate line/branch rule (approved) |
| Modified | `docs/quality-gates.md`, `docs/architecture.md`, `docs/reports/LATEST.md`, `docs/roadmap.md` | documentation and status |

Unchanged [Verified with `git diff main`]: `.claude/`, `uv.lock`,
`.pre-commit-config.yaml`, `dependencies = []`. `AGENTS.md` + `CLAUDE.md`: 160 lines.

## 5. Decisions

| Decision | Rationale | Alternatives | Record |
|---|---|---|---|
| 0.y.z: `MAJOR` bumps the minor version | application policy (H2 clarification) | strict SemVer major bump | ADR-0013 item 1 |
| `NONE` returns `None` for any valid version; release bumps from pre-release or build bases raise | SemVer defines no such bump | strip the pre-release | ADR-0013 item 2 |
| A scope may contain `:`; type and scope are checked before the separator | REQ-10 allows it; QA round 1 found it rejected | split at the first colon | plan step 3 (amended) |
| `next_version` refuses unknown levels and out-of-range directly built versions | code review rounds 1 and 2 | silent patch bump | plan (amended) |
| Coverage counts above 10^12 and a percent outside 0–100 are malformed (exit 2) | keeps every float finite (security round 2, code round 3) | catch `OverflowError` | `scripts/check_coverage.py` |
| Stored manifest uses a 12-character merge base | `sanitize()` treats 40 hex characters as a token | weaken the sanitiser | `docs/reports/M7-reviews/` |
| Near-miss spellings such as `BREAKING CHANGE : y` are knowingly not detected | strict detection kept by the human's decision before H3 (2026-12-22) | reject `BREAKING[ _-]+CHANGE` variants | ADR-0013 item 6 |
| REQ-3 also covers the footer section | wording amended to match the code (human decision, 2026-12-22) | change the code | Spec 001 REQ-3, AC-5 |

## 6. Commands executed

| Command | Result | Status |
|---|---|---|
| `uv lock --check` | resolved 20 packages, lock up to date | [Verified] |
| `uv run --locked ruff check` / `ruff format --check` | all checks passed / 85 files formatted | [Verified] |
| `uv run --locked --python 3.12 pytest` | 1007 passed, total coverage 100% | [Verified] |
| `uv run --locked --python 3.13 pytest` | 1007 passed, total coverage 100% | [Verified] |
| `uv run --locked python -I scripts/check_coverage.py` (after each run) | line 100.00%, branch 100.00%: OK | [Verified] |
| `uv run --locked pre-commit run --files <all tracked and new files>` | passed | [Verified] |
| `check-jsonschema` (Claude Code settings; GitHub workflow) | ok | [Verified] |
| relative-link check over docs, specs, skills, agents and root files | no broken links | [Verified] |
| `.claude/review/build_packet.py --base main --approve ci.yml --approve AGENTS.md --approve pyproject.toml` | decision complete, 0 excluded (each round) | [Verified] |

## 7. Tests and quality checks

| Check | Environment | Result | Status |
|---|---|---|---|
| Full suite | Windows 11, Python 3.12 | 1007 passed | [Verified] |
| Full suite | Windows 11, Python 3.13 | 1007 passed | [Verified] |
| Coverage `commits.py` / `version.py` | Windows, 3.12 and 3.13 | 130/130 lines, 50/50 branches / 71/71 lines, 34/34 branches | [Verified] |
| Separate line and branch gate | Windows, 3.12 and 3.13 | 100% / 100% | [Verified] |
| Mutation checks (scratch copy, final run) | Windows, 3.12 | 55 of 56 caught | [Verified] |
| CI run 51121035977 on `a0a6b9f` | GitHub Actions, Linux and Windows, 3.12 and 3.13 | 6/6 jobs passed; Windows 1007 passed, Linux 1003 passed and 4 skipped; line and branch 100% in every test job | [Verified] |

Mutation history: 33/36 at first (two test gaps fixed: `\d` instead of `[0-9]`,
booleans accepted), 50/51 after round 2 (one gap fixed: line numbers computed before
normalisation), 51/52 after round 3, 55/56 after
round 4 (four mutants added for its findings). The survivor, `str.splitlines` instead of
`split("\n")`, is equivalent: every extra separator of `splitlines` is rejected by the
character check first (confirmed by the QA reviewer).

## 8. Security considerations

- [Verified] No subprocess, network, file, clock or dynamic-code use in `releasenote`
  (`tests/test_purity.py`, AST allowlist); no runtime dependencies.
- [Verified] Regular expressions are anchored, with no nested quantifiers; inputs are
  bounded before `int()` (256 characters, 9 digits); the security reviewer confirmed
  linear parsing.
- [Verified] Error messages quote at most 40 characters through `repr()`.
- [Verified] The CI change adds one fixed command; permissions, pinned actions and
  `persist-credentials: false` are unchanged; no gate or threshold is weakened.
- [Verified] All three stored reports pass `validate(report, packet)` and contain
  nothing left to sanitise. `sanitize()` changed one line of the round-4 QA report: in
  two proposed test strings it took the end of `CHANGE:` plus an escaped tab for a
  Windows path (a false positive; no real path was present). Rounds 3 and 4 of the
  security review had no findings.
- Open for Spec 002: invisible and bidi-mark characters outside REQ-12 pass through;
  the changelog renderer must decide on escaping (security round 1, info).

## 9. Errors and fixes

| Round | Finding (severity, reviewer) | Fix |
|---|---|---|
| 1 | Scope containing `:` rejected, breaking change lost (high, QA; info, code) | header scanner looks for the separator after a closed scope |
| 1 | `json.loads` `ValueError`/`RecursionError` gave a traceback (low, security and code) | caught, exit 2, tests |
| 1 | `next_version` patched unknown levels (medium, code) | `BumpLevel(level)`, `VersionError` |
| 1 | Only 20 of 2,121 REQ-12 code points tested (medium, QA) | exhaustive test plus complement up to U+2FFFF |
| 1 | Digit-first footer tokens untested; leftover-file test; generic reasons; untested checker paths; CR line numbers; breaking negatives (QA) | tests added; reasons asserted per case |
| 1 | Stale status documents; tasks unchecked; standing-approval wording in T-15 (low/info, code and security) | updated; T-15 narrowed to the listed edits |
| 2 | Huge consistent counts overflowed a float (low, security) | `MAX_COUNT = 10**12` |
| 2 | Parentheses in descriptions untested; loose assertions; checker boundaries (QA) | tests added |
| 2 | Plan described the round-1 design; progress log; directly built `Version` unchecked (low, code) | plan and log updated; component check |
| 3 | Huge integer `percent_covered` overflowed (medium, code) | percent must be a number from 0 to 100 |
| 3 | Documented `NONE` order; plan leftovers; AC rows; manifest checks; boundary and level assertions (low/medium, code and QA) | documents, tests and `test_m7_review_reports` updated |
| 4 | Other breaking spellings: footers and body not asserted; REQ-3 wrongly called `breaking change: y` a footer (medium, QA) | test asserts body and footers; REQ-3 reworded; `BREAKING CHANGE #a` followed by a real breaking footer tested |
| 4 | Tab after the breaking colon, 0% and whole-number percent untested (low, QA) | tests added |
| 4 | Decided items still listed as open; `tasks.md` not `Done`; plan rows; a list in `quality-gates.md`; a docstring figure (low/info, code and QA) | corrected |
| 4 | ADR-0013 item 6 omits the "directly after body text" condition; REQ-7 says `NONE` always returns `None` (low, code) | wording clarified after the merge with the human's approval |

Other errors: the reviewer's estimate of 2,110 REQ-12 code points was wrong; the spec
ranges hold 2,121 [Verified]. A test helper overflowed on 10^400 and was rewritten.

## 10. Deviations from the specification

- The plan's header design (one regular expression plus a classifier) was replaced by a
  scanner, so that a scope may contain `:` as REQ-10 allows; the plan was amended.
- The plan's step order now normalises line endings before the character check, so error
  line numbers count logical lines.
- `next_version` checks the bump level and the core components before `NONE`; ADR-0013
  item 2 now says "from any valid version".
- REQ-3 said that a malformed breaking footer is rejected "after a blank line"; the code
  also rejects it inside the footer section. Resolved: REQ-3, AC-5 and plan step 5 were
  amended with the human's approval, and three tests were added. The code is unchanged.

## 11. Known limitations and technical debt

- Near-miss breaking spellings (`BREAKING CHANGE : y`, double space, underscore) are read
  as body or continuation text (ADR-0013 item 6).
- The stored manifest proves consistency with the final packet's summary, not with the
  ephemeral packet itself (QA round 2, info).
- The fixes made after round 3 were reviewed in round 4. The fixes made after round 4 are
  tests and documents only (no change in `src/` or `scripts/`). They are covered by the
  gates and the mutation run, but no reviewer subagent has seen them.
- Resolved after the merge: the wording of ADR-0013 item 6, REQ-7, REQ-13 and AC-16 now
  matches the code (the two proposals of code review round 4). No behaviour changed.

## 12. Acceptance criteria

| AC | Evidence | Status |
|---|---|---|
| AC-1 to AC-6, AC-13 to AC-15 | `tests/test_commits.py` | [Verified] |
| AC-7 to AC-9, AC-16 | `tests/test_version.py` | [Verified] |
| AC-10 | robustness tests in both files | [Verified] |
| AC-11 | `tests/test_purity.py` | [Verified] |
| AC-12 | `tests/framework/test_check_coverage.py`; CI step | [Verified], locally and in CI |
| AC-17 | ADR-0013 Accepted, linked from `docs/architecture.md` | [Verified] |
| AC-18 | three reports, `test_m7_review_reports` | [Verified] |
| AC-19 | this report, `LATEST.md`, roadmap | [Verified] |

## 13. Git status

- Branch `feat/commits-semver`, one commit ahead of `main` (`738b1e9`, the M6 record).
- Spec 001 is commit `a0a6b9f`; pull request [#9](https://github.com/kstyczen10/ai-workflow-template/pull/9) against `main`
  [Verified]. CI run 51121035977 on that commit passed 6/6.
- The documentation commit `8cf2976` recorded these results; CI run 51121886141 on it
  passed 6/6 [Verified].
- Merge [Verified]: squash `aab3335` on `main`, 2026-12-22T17:26:01Z, by the human. Its tree
  is identical to `8cf2976`. CI run 51122696997 on `main` passed 6/6: 1007 tests on
  Windows, 1003 passed and 4 skipped (Windows-only) on Linux, line and branch coverage
  100% in every test job.
- The independent review on the pull request ran its own standard-library assertions on
  Linux. It did not repeat the full test suite or the subagent reviews, and says so.

## 14. Recommended next steps

1. Spec 002 (Markdown changelog and CLI), including renderer escaping: approved at H1 and H2 on
   2026-12-22; see `specs/002-changelog-cli/`.

## 15. Items requiring human approval

None open for Spec 001. Strict malformed-breaking detection stays (decided before H3), and
the wording clarifications were approved after the merge.
