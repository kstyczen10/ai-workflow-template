# Milestone Report: M0 Foundation

## 1. Summary

| Field | Value |
|---|---|
| Milestone | M0 Foundation |
| Date | 2026-12-20 |
| Status | Complete, in code review |
| Branch | `chore/foundation` |
| Reviewer | Pending human review |

M0 establishes the documented requirements, architecture, roadmap and decision
records, the mandatory milestone reporting standard, the MIT license, and a
uv-managed Python project skeleton for the `releasenote` demo package with
Ruff, pytest and coverage configured. All local quality checks pass on
Windows with Python 3.12 and 3.13. No later milestone was started.

## 2. Objectives and scope

- Objective: record the approved Phase 01 plan in version control and create a
  minimal, verifiable Python project foundation.
- In scope: requirements, architecture, roadmap with per-milestone acceptance
  criteria, ADRs, reporting standard, license, `pyproject.toml`, `uv.lock`,
  package skeleton, smoke tests.
- Out of scope: CI, pre-commit, Claude Code configuration (`CLAUDE.md`,
  `AGENTS.md`, `.claude/`), hooks, skills, subagents, demo functionality, Docker.

## 3. Completed tasks

- [x] Created branch `chore/foundation` from `main` (`9d44406`).
- [x] Documented requirements, architecture and roadmap.
- [x] Recorded six ADRs (0001-0006).
- [x] Added MIT license (2026, Krystian Styczeń).
- [x] Created the uv-managed project skeleton and lockfile.
- [x] Added smoke tests.
- [x] Introduced the milestone reporting standard (template, this report, `LATEST.md`).
- [x] Ran lint, format, test, coverage and build checks.

## 4. Files

| Change | Path | Purpose |
|---|---|---|
| Created | `.gitattributes` | Normalize line endings to LF |
| Created | `.gitignore` | Ignore build artifacts, caches, `.venv`, `.env*`, `.claude/settings.local.json` |
| Created | `.python-version` | Default local interpreter 3.12 for uv |
| Created | `LICENSE` | MIT license |
| Modified | `README.md` | Status, quick start, documentation links |
| Created | `pyproject.toml` | Project metadata; Ruff, pytest and coverage configuration |
| Created | `uv.lock` | Locked development dependencies |
| Created | `src/releasenote/__init__.py` | Package skeleton with `__version__` |
| Created | `tests/test_smoke.py` | Import and version consistency tests |
| Created | `docs/requirements.md` | Functional and non-functional requirements |
| Created | `docs/architecture.md` | Target layout, roles, context, security, gates |
| Created | `docs/roadmap.md` | Milestones M0-M10, acceptance criteria, definition of done |
| Created | `docs/adr/0001-record-architecture-decisions.md` | ADR format |
| Created | `docs/adr/0002-python-toolchain.md` | uv, Ruff, pytest, Hatchling, Python 3.12/3.13 |
| Created | `docs/adr/0003-demo-application-releasenote.md` | Demo application choice |
| Created | `docs/adr/0004-agent-role-model.md` | Agent roles and boundaries |
| Created | `docs/adr/0005-security-and-approval-model.md` | Permissions and approval gates |
| Created | `docs/adr/0006-milestone-reporting.md` | Mandatory reporting standard |
| Created | `docs/reports/REPORT_TEMPLATE.md` | Reusable report template |
| Created | `docs/reports/M0-foundation.md` | This report |
| Created | `docs/reports/LATEST.md` | Concise latest-milestone summary |

No files were deleted.

## 5. Decisions

| Decision | Rationale | Alternatives | Record |
|---|---|---|---|
| uv for environments and dependencies | Lockfile, Python version management, fast, free | pip + venv, Poetry | ADR-0002 |
| Hatchling build backend (`>=1.27`) | Stable, backend-neutral; 1.27+ supports SPDX `license = "MIT"` | `uv_build` (needs a pin to a uv release) | ADR-0002 |
| Single-source version in `__init__.py` | Hatchling reads it; a test checks installed metadata matches | Static version in `pyproject.toml` | This report |
| `.python-version` = 3.12 | Default to the lowest supported version | 3.13 | ADR-0002 |
| Moderate Ruff rule set (E, W, F, I, UP, B, S, SIM, RUF) | Useful checks incl. security (`S`) without `ALL` noise | `ALL`, defaults only | ADR-0002 |
| pytest-cov, `fail_under = 90`, branch coverage | One command enforces the approved threshold | `coverage run -m pytest` | ADR-0002 |
| `.gitattributes` with `eol=lf` | Identical files across Windows and Linux | Per-user `core.autocrlf` | This report |
| No Claude Code configuration in M0 | Native formats must be verified first (M2-M6) | Early scaffolding | Roadmap |
| Mandatory milestone reports | Uniform, reviewable record for humans and agents | PR descriptions only | ADR-0006 |

## 6. Commands executed

| Command | Result | Status |
|---|---|---|
| `git switch -c chore/foundation` | Branch created from `main` at `9d44406` | [Verified] |
| `winget install --id astral-sh.uv -e --accept-source-agreements --disable-interactivity` | uv 0.14.0 installed; installer hash verified by winget | [Verified] |
| `uv sync` (first attempt, inside the agent sandbox) | Failed: Python 3.12 install error, see section 9 | [Verified] |
| `uv python install 3.12` (user's terminal) | Installed CPython 3.12.16 | [Verified] |
| `uv sync` | Created `.venv` and `uv.lock`; 10 packages installed | [Verified] |
| `uv lock --check` | Lockfile up to date | [Verified] |
| `uv run ruff check` | All checks passed | [Verified] |
| `uv run ruff format --check` | 15 files already formatted (final run, after reports were added) | [Verified] |
| `uv run pytest` | 2 passed, coverage 100% | [Verified] |
| `uv run --python 3.13 --isolated pytest` | 2 passed, coverage 100% | [Verified] |
| `uv build -o <scratch dir>` | sdist and wheel built outside the repository | [Verified] |

### Pre-commit validation (final run before commit)

| Command | Result | Status |
|---|---|---|
| `uv lock --check` | Resolved 10 packages; lockfile up to date | [Verified] |
| `uv run --locked ruff check` | All checks passed | [Verified] |
| `uv run --locked ruff format --check` | 15 files already formatted | [Verified] |
| `uv run --locked --python 3.12 pytest` | Python 3.12.16: 2 passed, coverage 100% | [Verified] |
| `uv run --locked --python 3.13 pytest` | Python 3.13.17: 2 passed, coverage 100% | [Verified] |
| `git checkout-index -a` into an empty scratch directory, then `uv sync --locked` and `uv run --locked pytest` (3.12 and 3.13) | Staged files alone install and pass: 2 passed on both versions | [Verified] |

### Pre-commit review findings

- Files to commit: 20 new, 1 modified (`README.md`). No deletions.
- Ignored and not committed: `.venv/`, `.coverage`, `.pytest_cache/`, `.ruff_cache/`. [Verified]
- `uv.lock` is included and contains no absolute paths (the project is `source = { editable = "." }`). [Verified]
- No credentials, tokens, private keys or private configuration found (keyword scan of all files to commit). [Verified]
- No personal filesystem paths in committed files; the only path reference is the generic `%APPDATA%` variable in section 9. [Verified]
- All relative Markdown links in `docs/` and `README.md` resolve. [Verified]
- Consistency fixes: added the reporting decision to the table in `requirements.md`;
  stated the Hatchling `>=1.27` minimum in ADR-0002.
- Observation: `uv run --python 3.13` (without `--isolated`) recreates the project
  `.venv` with that interpreter. Harmless locally; relevant for CI matrix design in M1.

## 7. Tests and quality checks

| Check | Environment | Result | Status |
|---|---|---|---|
| Ruff lint | Windows 11, Python 3.12.16, Ruff 0.17.8 | No issues | [Verified] |
| Ruff format | Windows 11, Ruff 0.17.8 | No changes needed | [Verified] |
| pytest | Windows 11, Python 3.12.16, pytest 9.2.0 | 2 passed | [Verified] |
| pytest | Windows 11, Python 3.13.17 | 2 passed | [Verified] |
| Coverage (line + branch) | Both interpreters | 100% of `src/releasenote` (1 statement); threshold 90% | [Verified] |
| Wheel metadata | Hatchling build | `License-Expression: MIT`, `Requires-Python: >=3.12`, `Version: 0.1.0` | [Verified] |
| Linux | - | Not run | [Assumed] to pass; verified by CI in M1 |

The 100% coverage reflects a one-statement package and is not yet a meaningful
quality signal; meaningful coverage starts with demo functionality in M7.

## 8. Security considerations

- No runtime dependencies; three direct development dependencies (pytest,
  pytest-cov, Ruff), pinned in `uv.lock`.
- `.gitignore` excludes `.env*` (except `.env.example`) and
  `.claude/settings.local.json`.
- Ruff `S` (bandit) rules are enabled for source code.
- No credentials, tokens or secrets were created, used or written.
- No secret scanning exists yet (planned for M1).

## 9. Errors and fixes

| Error | Cause | Fix |
|---|---|---|
| `uv` not installed | Not present on the machine | Installed via winget after explicit human approval |
| `uv sync` failed: "Missing expected target directory for Python minor version link" | The agent's sandboxed process writes to a private copy of `%APPDATA%`, where uv could not create its Python version link [Assumed cause] | Ran `uv python install 3.12` in the user's own terminal; `uv sync` then succeeded |
| `license = "MIT"` requires a recent build backend | SPDX license expressions need Hatchling 1.27+ | Pinned `hatchling>=1.27` in `[build-system]` |

## 10. Deviations from the specification

- The winget command included `--accept-source-agreements`, which accepted the
  winget source terms on the user's behalf without a separate confirmation.
  This should have been asked first.
- ADR-0006 and the reporting standard were added during M0 at the user's request
  (not part of the original M0 scope).

## 11. Known limitations and technical debt

- Tests were run only on Windows; Linux is unverified until CI (M1).
- Clean installation was verified from an export of the staged files before
  committing. The check from a real `git clone` of the commit runs after the
  commit and its result is recorded in the pull request description, because a
  report cannot contain results of steps that follow its own commit.
- No CI, pre-commit or secret scanning yet.
- Development dependency lower bounds (`pytest>=8`, `pytest-cov>=6`, `ruff>=0.8`)
  are loose; `uv.lock` pins actual versions. Updates via Dependabot in M1.
- `[VERIFY]` items in ADR-0004, ADR-0005 and the architecture document remain
  unverified by design; they are checked before M2-M6.

## 12. Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| Requirements, architecture, roadmap documents exist | Met | `docs/` |
| ADRs 0001-0006 exist | Met | `docs/adr/` |
| MIT license, 2026 Krystian Styczeń | Met | `LICENSE` |
| Report template, M0 report and `LATEST.md` exist | Met | `docs/reports/` |
| `uv sync` on a clean clone; `uv.lock` committed | Met (pending clone confirmation) | Clean export of staged files passes; `uv.lock` included in the M0 commit; clone check in the pull request |
| Ruff check and format pass | Met | Section 7 |
| pytest passes, coverage >= 90% | Met | Section 7 |
| Tests pass on 3.12 and 3.13 | Met | Section 7 |
| No runtime dependencies | Met | `dependencies = []` |
| No Claude Code configuration added | Met | No `.claude/`, `CLAUDE.md`, `AGENTS.md` |

## 13. Git status

| Field | Value |
|---|---|
| Branch | `chore/foundation` |
| Base | `main` at `9d44406` (Initial commit) |
| Commits in this milestone | One commit, `feat: establish AI workflow template foundation` (this report is part of it, so its SHA is given in the pull request and `git log`) |
| Working tree | Clean after the commit (ignored: `.venv/`, caches, `.coverage`) |
| Pushed | `chore/foundation` pushed with human approval after the clean-clone check; never to `main` |
| Pull request | Opened against `main`; not merged |

## 14. Recommended next steps

1. Independent code review of the pull request.
2. Merge after human approval.
3. Start M1 (Continuous integration): Linux verification, CI clean-clone check,
   pre-commit and secret scanning.

## 15. Items requiring human approval

- [x] Preliminary approval of the M0 changes (granted after independent report review).
- [x] Commit, push `chore/foundation` and open a pull request (granted).
- [ ] Approve and merge the pull request.
- [ ] Start M1.
