# Latest Milestone: M7 Demo Application `releasenote` (in progress)

- Date: 2026-12-22
- Status: Spec 001 (Conventional Commits parsing and SemVer) implemented and reviewed on `feat/commits-semver`; H3 approved, pull request [#9](https://github.com/kstyczen10/ai-workflow-template/pull/9) against `main` awaiting independent and human review. Spec 002 not started.
- Progress report: [M7-spec001-progress.md](M7-spec001-progress.md); review reports in [M7-reviews/](M7-reviews/).
- Previous: [M6-subagents.md](M6-subagents.md). M6 is merged (PR #8, squash `7cd1b00` on `main`); CI run 50914079529 on `main`: 6/6 jobs passed.

## Outcome (Spec 001)

- **Code:** `src/releasenote/commits.py` (`parse_commit`, `analyze`, `BumpLevel`) and `src/releasenote/version.py` (`parse_version`, `next_version`). Standard library only, pure functions, no runtime dependencies. [App] decisions are in ADR-0013 (Accepted).
- **Coverage gate:** `scripts/check_coverage.py` checks line and branch coverage (each >= 90%) from `build/coverage.json`. Missing, malformed or inconsistent data gives exit 2. It is wired into `pyproject.toml` and into a new CI step, and documented in `AGENTS.md` and `docs/quality-gates.md` (approved changes).
- **Reviews:** all three subagents ran four rounds on complete packets. Round 1 had one blocking finding (a scope containing `:` was rejected), fixed. Round 4 checked the changes made after round 3 and has no blocking findings. Its findings were fixed in tests and documents only (see the progress report).

## Verified

- 1007 tests pass on Python 3.12 and on 3.13 (Windows). Line and branch coverage of `releasenote` is 100%. The separate gate passes.
- CI run 51121035977 on `a0a6b9f` (Linux and Windows, Python 3.12 and 3.13): 6/6 jobs passed, including the new coverage step.
- Ruff, the lockfile check, pre-commit (gitleaks), the settings and workflow schemas and the links pass.
- 55 of 56 mutants are caught. The one survivor (`splitlines` instead of `split`) is equivalent.
- `.claude/`, `uv.lock`, `.pre-commit-config.yaml` and the dependencies are unchanged.

## NOT VERIFIED

- CI on the documentation commit that records these results: see the pull request.
- Carried over: the M6, M5 and M4 items in [M6-subagents.md](M6-subagents.md).

## Awaiting human approval

1. Merge of the Spec 001 pull request (human only), then the start of Spec 002.
2. Two wording corrections from review round 4: ADR-0013 item 6 (a malformed breaking line directly after body text is body text) and REQ-7/REQ-13 (`NONE` returns `None` for any valid version).
3. Carried over: the M5 manual scenarios; owner steps (enable private vulnerability reporting; delete scratch folders).

Decided before H3: strict malformed-breaking detection stays (ADR-0013 item 6); REQ-3 amended.
