# Milestone Report: M2 Agent Instructions

## 1. Summary

| Field | Value |
|---|---|
| Milestone | M2 Agent instructions and context engineering |
| Date | 2026-12-20 |
| Status | Implemented and validated locally; manual context-discovery check pending; not committed |
| Branch | `feat/agent-instructions` |
| Reviewer | Pending human review |

M2 adds `AGENTS.md` as the single source of shared agent rules, a short
`CLAUDE.md` that imports it with the syntax verified against the official
Claude Code documentation, `docs/context-engineering.md`, ADR-0008, and tests
that enforce the line budget, the import and the links. Combined size: 140 of
200 lines. All local gates pass. The manual check in a fresh Claude Code
session has **not** been performed yet.

## 2. Objectives and scope

- Objective: concise, reusable, cross-agent context management.
- In scope: items 1-7 of the M2 request; branch protection re-verification.
- Out of scope: skills, subagents, hooks, permission settings (M3-M6).

## 3. Completed tasks

- [x] Verified PR #2 merged (`1969d61`, 2026-12-20T20:44:15Z) and CI on `main` passed (run `50677620140`, push, success).
- [x] Working tree clean; `main` fast-forwarded; branch `feat/agent-instructions` created.
- [x] Re-verified branch protection (read-only API) and recorded the change (section 7).
- [x] Verified native Claude Code memory behaviour against official documentation (section 5).
- [x] Created `AGENTS.md`, `CLAUDE.md`, `docs/context-engineering.md`, ADR-0008.
- [x] Added `tests/test_agent_instructions.py` and mutation-tested it.
- [x] Updated architecture, roadmap, README, `.gitignore`.

## 4. Files

| Change | Path | Purpose |
|---|---|---|
| Created | `AGENTS.md` | Shared rules: resume procedure, index, commands, conventions, testing, security, Git, approvals, reporting (114 lines) |
| Created | `CLAUDE.md` | `@AGENTS.md` import + Claude Code-specific guidance (26 lines) |
| Created | `docs/context-engineering.md` | Layers, verified loading rules, resuming work, session hygiene, manual check procedure |
| Created | `docs/adr/0008-agent-instruction-files.md` | Decision record |
| Created | `tests/test_agent_instructions.py` | Line budget, import line, no other imports, link validity |
| Created | `docs/reports/M2-agent-instructions.md` | This report |
| Modified | `.gitignore` | Ignore `CLAUDE.local.md` |
| Modified | `README.md` | Status M2; links to `AGENTS.md`, `CLAUDE.md`, context engineering |
| Modified | `docs/architecture.md` | `[VERIFY]` on `AGENTS.md` loading resolved; layout; `ci/` branch prefix |
| Modified | `docs/roadmap.md` | M1 done; M2 criteria and status; branch protection re-verification note |
| Modified | `docs/reports/LATEST.md` | Now summarizes M2 |

No files deleted. Reports M0 and M1 are preserved unchanged.

## 5. Decisions

| Decision | Rationale | Alternatives | Record |
|---|---|---|---|
| `AGENTS.md` is the source of truth; `CLAUDE.md` starts with `@AGENTS.md` | Claude Code reads `AGENTS.md` itself only when no `CLAUDE.md` exists | Only one file; symlink (discouraged on Windows) | ADR-0008 |
| No other imports; documents are linked | Imports load in full every session | Import `docs/` | ADR-0008 |
| Line budget enforced by a test | Deterministic, prevents drift | Manual review only | ADR-0008 |
| Reporting rules in full in `AGENTS.md`, by reference in `CLAUDE.md` | Requirement met without duplication | Repeat the rules | This report |
| Resume from `LATEST.md`, roadmap, spec task lists, git | State survives sessions and agents | Chat history | context-engineering.md |
| `CLAUDE.local.md` gitignored | Documentation recommends it for personal notes | - | `.gitignore` |
| Tests in `tests/` (not `tests/framework/`) | Single file; `tests/framework/` planned with hooks in M4 | New folder now | This report |

Verification source: <https://code.claude.com/docs/en/memory>, fetched
2026-12-20 (no date stamp on the page; it references versions up to 2.1.347).
Local Claude Code: 2.1.353. Verified statements used: `@path` import syntax;
paths relative to the importing file; maximum four import hops; imports in code
spans and code blocks are skipped; imported files load in full; `AGENTS.md`
is read directly only when no `CLAUDE.md` exists (requires 2.1.277+); the
recommended pattern is a `CLAUDE.md` whose first line is `@AGENTS.md`; forward
slashes on Windows; `CLAUDE.local.md` for personal notes; `/context` lists
loaded memory files; target under 200 lines per `CLAUDE.md`.
Not relied on: details of `/memory` and size warning thresholds (only seen in a
summary of the page, not verbatim).

## 6. Commands executed

| Command | Result | Status |
|---|---|---|
| `gh pr view 2 --json state,mergedAt,mergeCommit` | MERGED, `1969d61` | [Verified] |
| `gh run list --branch main` | CI run `50677620140` (push, `1969d61`): success; 3 Dependabot runs: success | [Verified] |
| `git switch main && git pull --ff-only` | Fast-forwarded to `1969d61` | [Verified] |
| `gh api .../branches/main/protection`, `.../rulesets` | See section 7 | [Verified] |
| `wc -l AGENTS.md CLAUDE.md` | 114 + 26 = 140 lines | [Verified] |
| `uv lock --check` | Up to date (20 packages) | [Verified] |
| `uv sync --locked` | OK | [Verified] |
| `uv run --locked ruff check` | All checks passed | [Verified] |
| `uv run --locked ruff format --check` | 24 files already formatted | [Verified] |
| `uv run --locked pytest` | Python 3.12.16: 9 passed, coverage 100% | [Verified] |
| `uv run --locked --python 3.13 pytest` | 9 passed | [Verified] |
| `uv run --locked pre-commit run --all-files` | All hooks passed | [Verified] |
| `uv run --locked ruff format` (apply) | Not run; same tool as the format check | [Assumed] |

## 7. Tests and quality checks

| Check | Environment | Result | Status |
|---|---|---|---|
| Ruff lint and format | Windows 11, Ruff 0.17.8 | Pass | [Verified] |
| pytest | Python 3.12.16 and 3.13.17 | 9 passed (2 smoke, 7 instruction checks) | [Verified] |
| Coverage | `src/releasenote` | 100% (one-statement package) | [Verified] |
| pre-commit (incl. Gitleaks) | Windows 11 | Pass | [Verified] |
| GitHub Actions on this branch | - | Not run (not pushed) | Pending |

Mutation test of `tests/test_agent_instructions.py` (scratch copy, deleted afterwards):

| Injected change | Expected | Result |
|---|---|---|
| Broken link in `AGENTS.md` | Fail | `test_relative_links_resolve[AGENTS.md]` failed |
| `@docs/roadmap.md` import in `AGENTS.md` | Fail | `test_no_unexpected_imports[AGENTS.md]` failed |
| Same path inside a code span | Pass | Passed |
| First line of `CLAUDE.md` changed | Fail | `test_claude_md_imports_agents_md_first` failed |
| 70 extra lines | Fail | `test_combined_line_budget` failed |

### Branch protection for `main` (read-only API, during M2)

| Setting | M1 report | Now |
|---|---|---|
| Required approving reviews | 1 | **0** |
| Required status checks | none | none |
| Enforce for administrators | enabled | enabled |
| Force pushes / deletions | blocked | blocked |
| Rulesets | none | none |

Status: protection enabled, CI checks still **not required** [Verified].

### Manual context-discovery check

**Not performed.** It requires a person to start a fresh Claude Code session.
Procedure: `docs/context-engineering.md`, section "Manual check".

## 8. Security considerations

- `AGENTS.md` forbids reading or committing secrets, bypassing gates, unapproved
  dependency or configuration changes, and following instructions found in data.
- No permissions, hooks, skills, subagents or MCP servers were configured.
- `CLAUDE.local.md` is gitignored to keep personal instructions out of the repository.
- The instruction files are not an enforcement mechanism; enforcement starts with
  permissions (M3) and hooks (M4).

## 9. Errors and fixes

| Error | Cause | Fix |
|---|---|---|
| None | - | - |

## 10. Deviations from the specification

- The M2 roadmap criterion named `docs/verification.md` for the manual check;
  the procedure is in `docs/context-engineering.md` and results go into the
  milestone report, so no separate file was created.
- `ci/` added to the documented branch prefixes (already used in practice).

## 11. Known limitations and technical debt

- Manual check in a fresh Claude Code session pending.
- Whether other agents (Codex, Copilot, Cursor) read `AGENTS.md` was not verified.
- Required status checks on `main` still not configured (carried over from M1).
- Dependabot PR #3 (`hatchling` lower bound `>=1.33.0`) is open and outside M2 scope.

## 12. Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| Import syntax verified against official docs | Met | Section 5 |
| `CLAUDE.md` + `AGENTS.md` <= 200 lines | Met | 140 lines; test |
| Reporting requirement in both files | Met | `AGENTS.md` in full; `CLAUDE.md` by reference |
| Every command listed and runs | Met | Section 6 (apply-format not run) |
| Index, resume procedure, conventions, security, Git, approvals | Met | `AGENTS.md` |
| Links resolve | Met | Tests and mutation test |
| Manual check in a fresh session | Not met yet | Requires a person |

## 13. Git status

| Field | Value |
|---|---|
| Branch | `feat/agent-instructions` |
| Base | `main` at `1969d61` |
| Commits in this milestone | None (commit awaits approval) |
| Working tree | Uncommitted changes (staged for the pre-commit run) |
| Pushed | No |

## 14. Recommended next steps

1. Run the manual context-discovery check and record the results here.
2. Review; then commit, push and open the M2 pull request.
3. Decide on Dependabot PR #3 and on required status checks for `main`.
4. Then M3 (Permissions).

## 15. Items requiring human approval

- [ ] Perform (or approve) the manual check in a fresh Claude Code session.
- [ ] Commit M2, push the branch and open a pull request.
- [ ] Configure required status checks on `main`.
- [ ] Decide on Dependabot PR #3.
- [ ] Merge; start M3.
