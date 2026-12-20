# Milestone Report: M1 Continuous Integration

## 1. Summary

| Field | Value |
|---|---|
| Milestone | M1 Continuous integration |
| Date | 2026-12-20 |
| Status | Implemented; CI run #1 passed (6/6 jobs); branch protection partially configured; pending merge approval |
| Branch | `feat/continuous-integration` |
| Reviewer | Independent AI review on PR #2 (advisory, no blocking findings); human approval pending |

M1 adds a GitHub Actions workflow (lint, format, hygiene, OS x Python test
matrix, full-history secret scan), a pre-commit configuration with Gitleaks,
Dependabot, pull request and issue templates, locked quick-start commands, and
quality gate documentation. Recommendations from the independent review of
PR #1 are incorporated. All local checks pass on Windows. GitHub Actions run
#1 (ID 50676337474) passed all six jobs in 36 seconds. Branch protection on
`main` exists but does not yet require the CI status checks (section 7).

## 2. Objectives and scope

- Objective: automated, reproducible, least-privilege quality gates (L1 and L2).
- In scope: items 1-10 of the M1 request; review follow-ups from PR #1.
- Out of scope: M2 and later (agent instructions, permissions, hooks); enabling
  branch protection (manual repository setting).

## 3. Completed tasks

- [x] Verified PR #1 is merged (`adfdd2c`, 2026-12-20T20:20:41Z) and read its review.
- [x] Fast-forwarded `main`; created `feat/continuous-integration`.
- [x] Verified configuration formats and versions against official sources (section 5).
- [x] Added CI workflow, pre-commit config, Dependabot config, PR and issue templates.
- [x] Added pre-commit as a locked development dependency.
- [x] Updated README quick start to locked commands.
- [x] Documented quality gates, coverage semantics, reproducibility limits and branch protection.
- [x] Recorded ADR-0007.
- [x] Ran local checks and tested the secret scanner in an isolated repository.
- [x] Read the PR #2 review and CI run #1 logs; recorded results, durations and branch protection state; documented large-file hook scope, Python patch versions and branch protection guidance in `quality-gates.md`.

## 4. Files

| Change | Path | Purpose |
|---|---|---|
| Created | `.github/workflows/ci.yml` | CI: `quality`, `test` matrix, `secret-scan` |
| Created | `.pre-commit-config.yaml` | L1 hooks: hygiene, Gitleaks, Ruff via uv |
| Created | `.github/dependabot.yml` | Weekly updates: GitHub Actions, uv, pre-commit |
| Created | `.github/pull_request_template.md` | Spec link, gate checklist, AI disclosure |
| Created | `.github/ISSUE_TEMPLATE/bug_report.yml` | Bug issue form |
| Created | `.github/ISSUE_TEMPLATE/feature_request.yml` | Feature issue form |
| Created | `.github/ISSUE_TEMPLATE/config.yml` | Disable blank issues |
| Created | `docs/quality-gates.md` | Commands, hooks, CI jobs, coverage, limits, branch protection |
| Created | `docs/adr/0007-ci-and-secret-scanning.md` | CI and secret scanning decisions |
| Created | `docs/reports/M1-continuous-integration.md` | This report |
| Modified | `README.md` | CI badge, status, locked quick start, docs link |
| Modified | `pyproject.toml` | `pre-commit>=4.7` added to the dev group |
| Modified | `uv.lock` | Locks pre-commit and its dependencies (10 -> 20 packages) |
| Modified | `docs/roadmap.md` | M0 done; M1 criteria refined and statuses |
| Modified | `docs/architecture.md` | Layout lists `docs/quality-gates.md` |
| Modified | `docs/reports/LATEST.md` | Now summarizes M1 |

No files deleted. The M0 report is preserved unchanged.

## 5. Decisions

| Decision | Rationale | Alternatives | Record |
|---|---|---|---|
| Actions pinned by commit SHA: `actions/checkout` v7.0.1 `3d3c42e…`, `astral-sh/setup-uv` v10.4.2 `36300ba…` | Tags are mutable | `@v7` tags | ADR-0007 |
| uv pinned to `0.14.0` in CI | Reproducible toolchain | `latest` | ADR-0007 |
| Gitleaks 8.30.1: pre-commit hook locally, checksum-verified release binary in CI | No third-party action or extra token; CI scans full history | `gitleaks-action` | ADR-0007 |
| pre-commit 4.7.0 as a locked dev dependency | Its dependencies are locked too | `uvx pre-commit` | ADR-0007 |
| Ruff hooks call `uv run --locked ruff` | One Ruff version source (`uv.lock`) | `ruff-pre-commit` repo | ADR-0007 |
| Ruff format hook includes Markdown | Ruff 0.17.8 formats Markdown files too (observed: 18 files incl. docs) | Python only | This report |
| `no-commit-to-branch` hook | Local guard against commits on `main`; skipped in CI | None | quality-gates.md |
| `shell: bash` for all CI steps | Same scripts on Windows and Linux runners | Per-OS scripts | This report |
| Explicit interpreter assertion in the test job | Fails if `UV_PYTHON` were ignored and `.python-version` used | Trust setup | This report |
| Dependabot: github-actions, uv, pre-commit; weekly; grouped | Supported ecosystems per GitHub docs | Renovate | ADR-0007 |

Sources checked: `action.yml` of setup-uv v10.4.2 and checkout v7.0.1;
`.pre-commit-hooks.yaml` of gitleaks v8.30.1 and pre-commit-hooks v6.0.0;
pre-commit v4.7.0 `languages/golang.py` (Go bootstrap); Gitleaks README v8.30.1;
GitHub Docs (`github/docs` repository): Dependabot options reference, supported
ecosystems (uv, pre-commit, github-actions), issue form and form schema syntax.
Not verified: GitHub Actions workflow syntax against a linter (actionlint not
installed); it is validated only by YAML parsing until the first run.

## 6. Commands executed

| Command | Result | Status |
|---|---|---|
| `gh pr view 1 ...` | State MERGED, merge commit `adfdd2c`; one advisory review | [Verified] |
| `git switch main && git pull --ff-only` | Fast-forwarded to `adfdd2c` | [Verified] |
| `git switch -c feat/continuous-integration` | Branch created | [Verified] |
| `gh api .../releases/latest`, `.../commits/<tag>` | Tags and commit SHAs listed in section 5 | [Verified] |
| `curl .../gitleaks_8.30.1_checksums.txt` | Linux x64 SHA-256 `551f6fc8…70eb` | [Verified] |
| `uv add --dev "pre-commit>=4.7"` | pre-commit 4.7.0 and 9 dependencies locked | [Verified] |
| `uv lock --check` | 20 packages; up to date | [Verified] |
| `uv run --locked ruff check` | All checks passed | [Verified] |
| `uv run --locked ruff format --check` | 18 files already formatted | [Verified] |
| `uv run --locked --python 3.12 pytest` | 2 passed, coverage 100% | [Verified] |
| `uv run --locked --python 3.13 pytest` | 2 passed, coverage 100% | [Verified] |
| `git add -A && uv run --locked pre-commit run --all-files` | All 13 hooks passed (`check-illegal-windows-names`: no matching files) | [Verified] |
| Secret scanner test (section 7) | Blocked and detected as expected | [Verified] |
| `gh api .../actions/runs/50676337474/jobs`, `gh run view 50676337474 --log` | 6 jobs, all `success`; timings and log evidence in section 7 | [Verified] |
| `gh api .../branches/main/protection`, `.../rulesets` | Classic protection enabled; no required status checks; no rulesets | [Verified] |

## 7. Tests and quality checks

### Local (Windows 11, uv 0.14.0)

| Check | Result | Status |
|---|---|---|
| Ruff lint / format | Pass (Ruff 0.17.8) | [Verified] |
| pytest, Python 3.12.16 | 2 passed, coverage 100% | [Verified] |
| pytest, Python 3.13.17 | 2 passed, coverage 100% | [Verified] |
| YAML/TOML parsing (`check-yaml`, `check-toml`) incl. workflow, Dependabot, issue forms | Pass | [Verified] |
| pre-commit, all hooks | Pass | [Verified] |

### Secret scanner (isolated scratch repository outside the project, deleted afterwards)

| Scenario | Expected | Result | Status |
|---|---|---|---|
| Clean file staged, gitleaks hook | Pass | Passed | [Verified] |
| Randomly generated `ghp_`-format token staged (synthetic, generated at runtime, never committed to this project or published) | Fail | Hook failed, `RuleID: github-pat`, secret redacted | [Verified] |
| `gitleaks git` on the isolated repo after committing the fixture | Exit 1 | `leaks found: 1`, exit 1 | [Verified] |
| `gitleaks git` on this project's history | Exit 0 | No leaks found, exit 0 | [Verified] |
| `gitleaks dir` on `src`, `tests`, `docs`, `.github` | Exit 0 | No leaks found | [Verified] |

### GitHub Actions

Run #1: ID `50676337474`, event `pull_request`, head `0907c79`, attempt 1.
Started 2026-12-20T20:31:51Z, completed 20:32:27Z: **36 seconds** end to end.
Source: GitHub Actions API (`actions/runs/.../jobs`) and full job logs (`gh run view --log`).

| Job | Conclusion | Duration | Evidence from the log | Status |
|---|---|---|---|---|
| Lint, format and hygiene | success | 16 s | Lockfile resolved 20 packages; Ruff lint passed; 19 files already formatted; 8 hygiene hooks passed | [Verified] |
| Test (ubuntu-latest, Python 3.12) | success | 9 s | Python 3.12.16; 2 passed; coverage 100% | [Verified] |
| Test (ubuntu-latest, Python 3.13) | success | 12 s | Python 3.13.18; 2 passed; coverage 100% | [Verified] |
| Test (windows-latest, Python 3.12) | success | 21 s | Python **3.12.10**; 2 passed; coverage 100% | [Verified] |
| Test (windows-latest, Python 3.13) | success | 27 s | Python 3.13.17; 2 passed; coverage 100% | [Verified] |
| Secret scan (full history) | success | 5 s | Gitleaks archive checksum `OK`; "no leaks found" | [Verified] |

Finding: the matrix pins the Python minor version only. On the Windows 3.12
job uv used the runner's preinstalled 3.12.10, while other jobs used newer
patch releases. The interpreter assertion checks the minor version, as intended;
patch versions are not pinned and may differ between runners.

### Branch protection for `main`

Queried 2026-12-20 via `GET /repos/{owner}/{repo}/branches/main/protection`
and `/rulesets` (no rulesets exist). Classic branch protection is enabled:

| Setting | Value | Assessment |
|---|---|---|
| Require pull request | Enabled, 1 approving review required | Approval count may block a single maintainer (cannot approve own PR) |
| Enforce for administrators | Enabled | Combined with the above, the owner cannot merge alone |
| Required status checks | **None** (`contexts: []`, `checks: []`) | CI does not yet block merging |
| Force pushes / deletions | Blocked | As intended |

Status: **partially configured** [Verified]. Not changed by the agent.

Coverage note: coverage.py reports one combined figure for statements and
branches. 100% of a one-statement package is not a meaningful quality signal.

## 8. Security considerations

- Workflow permissions `contents: read`; checkout with `persist-credentials: false`.
- No secrets, tokens or paid services referenced; `GITHUB_TOKEN` is not used by any step.
- All external code pinned: action SHAs, hook SHAs, uv version, Gitleaks binary SHA-256, `uv.lock`.
- The synthetic token existed only in a scratch repository outside the project,
  was redacted in all output, and the repository was deleted after the test.
- No MCP integration added or activated.
- No system software installed. pre-commit downloaded a Go toolchain and the
  Gitleaks sources into its user cache (`~/.cache/pre-commit`) to build the hook.
- Residual risk: Dependabot does not update the uv version or the Gitleaks
  version/checksum in `ci.yml`.

## 9. Errors and fixes

| Error | Cause | Fix |
|---|---|---|
| None blocking | - | - |
| `.venv` recreated when switching interpreters | `uv run --python X` replaces the project environment | None needed; documented behaviour |

## 10. Deviations from the specification

- Roadmap criterion "a planted fake secret on a test branch fails the check" was
  replaced by a test with a synthetic fixture in an isolated local repository,
  following the PR #1 review and the M1 security requirements (no token-like
  string is published).
- Ruff lint runs in CI on Ubuntu only; the test matrix covers Windows and Linux.
  Ruff output does not depend on the OS.
- Files were staged (`git add -A`) so pre-commit could check new files; nothing was committed.

## 11. Known limitations and technical debt

- Required status checks are not configured on `main`; approval settings may lock out a single maintainer (section 7).
- Python patch versions in CI are not pinned (Windows 3.12 job used 3.12.10).
- Workflow not linted with actionlint (follow-up suggested by the PR #2 review).
- `check-added-large-files` checks only newly added files by default, not the whole repository (documented in `quality-gates.md`).
- CI duration is measured on one run only (36 s).
- `hatchling>=1.27` has no upper bound (documented in `quality-gates.md`).
- First pre-commit run per machine downloads Go (~minutes).
- Checks named in branch protection must match job names; renaming jobs requires updating the setting.

## 12. Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| Workflow runs Ruff and pytest on the OS x Python matrix | Met (configured) | `ci.yml` |
| All CI jobs pass on the M1 pull request | Met | Run 50676337474: 6/6 success |
| Actions SHA-pinned; uv pinned; cache enabled | Met | `ci.yml` |
| `uv sync --locked`; locked README quick start | Met | `ci.yml`, `README.md` |
| No repository secrets or paid services | Met | `ci.yml` |
| Least-privilege permissions | Met | `ci.yml` |
| Secret scanner in pre-commit and CI | Met | Section 7 (local hook; CI full-history scan passed) |
| Synthetic secret blocked/detected in isolated repo | Met | Section 7 |
| Pre-commit, Dependabot, templates exist and parse | Met | Section 7 |
| PR template contents | Met | `pull_request_template.md` |
| CI duration < 5 min | Met | 36 s on run 50676337474 |
| Branch protection configured | Partially met | Enabled, but no required status checks (section 7) |

## 13. Git status

| Field | Value |
|---|---|
| Branch | `feat/continuous-integration` |
| Base | `main` at `adfdd2c` |
| Commits in this milestone | `0907c79` ci: add continuous integration and quality gates; plus a documentation commit recording CI results (SHA in the pull request) |
| Working tree | Clean after the commit |
| Pushed | `feat/continuous-integration` pushed with human approval; never to `main` |
| Pull request | Opened against `main`; not merged |

## 14. Recommended next steps

1. Repository owner: add the six CI jobs as required status checks on `main`
   and review the approval setting (see `docs/quality-gates.md`).
2. Re-verify branch protection and record it before M1 closure.
3. Merge PR #2 after human approval.
4. Optional follow-up: add actionlint to CI.
5. Then M2 (Agent instructions).

## 15. Items requiring human approval

- [x] Commit M1, push the branch and open a pull request (approved 2026-12-20).
- [x] Commit and push the CI results documentation update to PR #2 (approved 2026-12-20).
- [ ] Complete branch protection on GitHub: required status checks, approval setting.
- [ ] Merge the M1 pull request.
- [ ] Start M2.
