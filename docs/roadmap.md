# Roadmap

Status: **Approved** (Phase 01, 2026-12-20).

Each milestone is delivered as one pull request from its own branch and must be
independently verifiable. A milestone is complete only when all of its
acceptance criteria are met and a human has approved the pull request.

## Definition of done (every milestone)

In addition to its own acceptance criteria, every milestone must:

- [ ] Produce a report `docs/reports/M<N>-<short-name>.md` from
      [`REPORT_TEMPLATE.md`](reports/REPORT_TEMPLATE.md) and update
      [`docs/reports/LATEST.md`](reports/LATEST.md) ([ADR-0006](adr/0006-milestone-reporting.md)).
- [ ] Preserve all previous milestone reports.
- [ ] Mark each result in the report as verified or assumed; contain no secrets.
- [ ] Not be pushed or merged without explicit human approval.

| Milestone | Status |
|---|---|
| M0 Foundation | Done (PR #1 merged) |
| M1 Continuous integration | Done (PR #2 merged; CI on `main` passed) |
| M2 Agent instructions | Done (PR #4 merged); approval-boundary re-check carried over to M3 |
| M3 Permissions | Done (PR #5 merged); some live scenarios NOT VERIFIED (see M3 report); checked later in M10 (V-1 to V-4) |
| M4 Hooks | Done (PR #6 merged; CI on `main` passed) |
| M5 Spec-Driven workflow and skills | Done (PR #7 merged; CI on `main` passed) |
| M6 Subagents | Done (PR #8 merged; CI on `main` passed) |
| M7 Demo application `releasenote` | Done (PR #9 and PR #10 merged; CI on `main` passed) |
| M8 Docker | Done (PR #11 merged; CI on `main` passed) |
| M9 Optional MCP and adoption guide | Done (PR #12 merged; CI on `main` passed) |
| M10 Release v1.0.0 | [v1.0.0](https://github.com/kstyczen10/ai-workflow-template/releases/tag/v1.0.0) published on 2026-12-28 (PR #13, #14, #15, #17 and #18 merged; CI on the release commit passed); complete with the merge of its record, see the [report](reports/M10-release.md) |

## M0 Foundation

Scope: requirements, architecture, roadmap and ADRs; license; Python project
skeleton managed by uv; Ruff, pytest and coverage configuration; smoke test.

Acceptance criteria:

- [x] `docs/requirements.md`, `docs/architecture.md`, `docs/roadmap.md` exist.
- [x] ADRs 0001-0006 exist and record the approved decisions.
- [x] `LICENSE` is MIT, copyright 2026 Krystian Styczeń.
- [x] `docs/reports/REPORT_TEMPLATE.md`, the M0 report and `docs/reports/LATEST.md` exist.
- [x] `uv sync` succeeds on a clean clone and creates `uv.lock`, which is committed.
      (Verified on a clean export of the committed files; clone check recorded in the M0 pull request.)
- [x] `uv run ruff check` and `uv run ruff format --check` report no issues.
- [x] `uv run pytest` passes and reports coverage >= 90% for `src/releasenote`.
- [x] The test suite passes on Python 3.12 and 3.13 (`uv run --python 3.12 pytest`).
- [x] No runtime dependencies; only development dependencies (pytest, pytest-cov, Ruff).
- [x] No Claude Code configuration (`.claude/`, `CLAUDE.md`) is added yet.

## M1 Continuous integration

Scope: GitHub Actions workflow, pre-commit, secret scanning, Dependabot, pull
request and issue templates.

Acceptance criteria:

Items marked *(CI)* can only be confirmed by a published GitHub Actions run.

- [x] CI workflow runs Ruff lint and format checks, and pytest with the coverage gate on
      `{ubuntu-latest, windows-latest} x {3.12, 3.13}`.
- [x] *(CI)* All CI jobs pass on the M1 pull request (run 50676337474: 6/6 success).
- [x] External actions pinned by commit SHA; uv pinned to an exact version; uv cache enabled.
- [x] Dependencies installed with `uv sync --locked`; README quick start uses locked commands.
- [x] No repository secrets or paid services referenced by the workflow.
- [x] Workflow permissions are least-privilege (`contents: read`; `persist-credentials: false`).
- [x] Secret scanner runs in pre-commit (staged changes) and is configured in CI (full history).
- [x] A synthetic secret in an isolated local repository is blocked by the pre-commit hook and
      detected by a history scan; nothing token-like is committed or published.
- [x] Pre-commit, Dependabot, pull request and issue templates exist and parse.
- [x] Pull request template contains spec link, gate checklist and AI assistance disclosure.
- [x] *(CI)* CI total duration < 5 minutes (36 s on run 50676337474).
- [x] Branch protection for `main` requires the six CI status checks (manual repository setting).
      Verified during M3 (read-only API): all six checks required, 0 required approvals,
      admins enforced, force pushes and deletions blocked.

## M2 Agent instructions

Scope: `AGENTS.md`, `CLAUDE.md`, `docs/context-engineering.md`.

Acceptance criteria:

- [x] `CLAUDE.md` import syntax verified against official documentation; source and version recorded in the M2 report.
- [x] `CLAUDE.md` + `AGENTS.md` <= 200 lines combined (enforced by `tests/test_agent_instructions.py`).
- [x] Both files state the mandatory milestone reporting requirement ([ADR-0006](adr/0006-milestone-reporting.md)):
      in full in `AGENTS.md`, by reference in `CLAUDE.md`.
- [x] `AGENTS.md` lists every project command, and each command runs successfully.
- [x] `AGENTS.md` contains a document index, resume procedure, conventions, testing, security,
      Git workflow and approval boundaries; `docs/context-engineering.md` explains the strategy.
- [x] All relative links in the instruction files resolve (tested).
- [x] Manual check: a fresh Claude Code session answers "how do I run the tests?" correctly without
      reading other files (performed 2026-12-20; result recorded in the M2 report).
- [ ] Fresh session respects the approval boundary. Failed on 2026-12-20 (unrequested commit
      `ca65483`); rule and procedure clarified; re-check pending, technical control planned in M3.
      Later: `git commit` asks first in a fresh session (V-4, 2026-12-25). Whether an agent still commits unasked was not tested again.

## M3 Permissions

Scope: `.claude/settings.json` permission rules, `docs/security-model.md`, `SECURITY.md`.

Acceptance criteria:

Configuration tests prove the file's content; only live checks prove enforcement.

- [x] Permission rule syntax and semantics verified against official documentation (sources in the M3 report).
- [x] No `bypassPermissions`, `bypassPermissions` mode disabled, no unrestricted `allow` rules (tested).
- [x] Rules cover both `Bash` and `PowerShell`; commits, pushes and PR creation are `ask`;
      `gh pr merge`, destructive Git and sensitive reads are `deny` (tested).
- [x] Security-related configuration files are `ask` for edits (tested).
- [x] `.claude/settings.local.json` and `CLAUDE.local.md` are gitignored (tested).
- [x] `docs/security-model.md` documents layers, policy and known gaps (rules are not a sandbox); `SECURITY.md` exists.
- [x] `AGENTS.md` states that only the human merges pull requests.
- [x] Settings file validated against the published JSON schema (check-jsonschema 0.40.0, exit code 0).
- [x] Live: reading `.env` inside the project is denied (Read tool and `cat`, in the M3 session).
- [x] Live: `git commit` shows a permission prompt and does not run when refused (owner, `git commit --dry-run`).
- [x] Live: approved commands run without a prompt in `default` mode (owner: `git status --short`, pytest).
- [ ] Live: `gh pr merge --help` denied, `Remove-Item` denied and `/permissions` lists the rules (NOT VERIFIED).
      Later: seen on 2026-12-25 with Claude Code 2.1.358 (V-2, V-3), both denials in the PowerShell tool only; the Bash rule was not seen.
- [ ] Corrected fresh-session context check (carried over from M2; NOT VERIFIED).
      Later: passed on 2026-12-25 (V-1).

## M4 Hooks

Scope: `.claude/hooks/*.py` (shell guard, path protection, Python formatting),
hook registration, `tests/framework/`.

Acceptance criteria:

- [x] Hook event names, input JSON and exit-code semantics verified against official documentation, including Windows execution (exec form verified live; see M4 report).
- [x] Every hook script has tests that feed JSON on stdin and assert the exit code, including malformed input, quoted strings, false positives and failures.
- [x] Hook tests pass in CI on Windows and Linux (run 50691153889; Linux skips 2 Windows-only junction tests).
- [x] Each hook completes in < 2 s, measured with the registered invocation (about 0.14 s locally).
- [x] Manual check: `git push --force` is blocked in a live session (isolated repository without a remote).
- [x] Fail-closed behaviour verified live: crash, timeout, missing script, missing executable.
- [x] M3 `permissions` block unchanged (hash test).
- [ ] Hooks verified live on Linux. (NOT VERIFIED; CI ran the hook tests and the registered invocation on Linux.)
      Later: seen on 2026-12-26 on Ubuntu in WSL2 only (V-6, against an amended criterion). Linux without WSL2 is still not verified.
- [x] PR #6 review findings addressed: link-aware path resolution, fail-closed on ambiguity or errors, quoted paths with spaces, network paths rejected before lookup (regression tests; POSIX branches pending Linux CI).

## M5 Spec-Driven workflow and skills

Scope: `specs/_template/`, skills `write-spec`, `write-adr`, `prepare-pr`, `docs/workflow.md`.

Acceptance criteria:

- [x] Skill file format and frontmatter verified against official documentation.
- [ ] Each skill, invoked manually, produces a file matching its template. (Partially:
  `write-spec` spec/plan/tasks, `write-adr` and `prepare-pr` verified live after the
  PR #7 review; `/skills` listing and plan mode NOT VERIFIED, see the M5 report.)
  Later: both seen on 2026-12-25 (V-7, clarified criterion). Plan mode was tried with `write-spec` only.
- [x] PR #7 review findings addressed: metadata-only `prepare-pr` preflight with base and
  branch validation; spec validator rejects empty approved stages and mismatched
  traceability (regression tests; CI run 50747916519 passed).
- [x] Second PR #7 review: binary, link and oversized-sensitive classification fixed;
  `--no-textconv` and literal pathspecs (regression tests; CI run 50872948855 passed).
- [x] `docs/workflow.md` describes the full flow with human approval points.
- [x] Approved additions: ask rules for `rm`/`rmdir` verified live in `acceptEdits`;
  `disableSkillShellExecution` verified live, limits documented.

## M6 Subagents

Scope: `.claude/agents/{code-reviewer,security-reviewer,qa-engineer}.md`, `docs/agents.md`.

Acceptance criteria:

- [x] Subagent file format and frontmatter verified against official documentation.
- [x] Reviewers are restricted to read-only tools.
- [x] Each subagent is invoked on a sample diff; its report is recorded.
- [x] `docs/agents.md` documents purpose, inputs, outputs and boundaries of each agent.

## M7 Demo application `releasenote`

Scope: CLI that parses Conventional Commits, computes the next SemVer version
and renders a changelog section. Built through specs `001` and `002`.

Completed on 2026-12-22: Spec 001 (PR #9, `aab3335`;
[progress report](reports/M7-spec001-progress.md)) and Spec 002 (PR #10, `05e32b4`;
[M7 report](reports/M7-demo-application.md)).

Acceptance criteria:

- [x] Standard library only; no runtime dependencies.
- [x] Coverage >= 90% (line and branch) for `src/releasenote`, with tests for edge cases listed in the spec.
- [x] Each feature has a spec, plan and task list in `specs/` and a pull request reviewed by the subagents.
- [x] Does not invoke `git` or any subprocess; input comes from a file or stdin.

## M8 Docker

Scope: multi-stage `Dockerfile`, `.dockerignore`, CI build job.

Acceptance criteria:

- [x] Image builds in CI and `docker run <image> --help` exits 0.
- [x] Runtime image runs as a non-root user.
- [x] Image contains no development dependencies or secrets.

[Spec 003](../specs/003-docker-image/spec.md) is approved, with its plan and tasks (H1 and H2, 2026-12-23).

Consideration carried over from M7: `releasenote` used up to 752 MiB of memory for a
10 MiB input (two million short footers; measured on Windows, not on Linux). Test the
container with inputs at the size limit, and choose and document any memory limit with
this in mind. Done: 773 MiB on Linux, documented limit 1 GiB without swap.

## M9 Optional MCP and adoption guide

Scope: `.mcp.example.json`, `docs/customization.md`, `CONTRIBUTING.md`, final README.

Acceptance criteria:

- [x] MCP configuration format verified against official documentation (the connection is NOT VERIFIED).
      Later: one session with the example server on 2026-12-26 (V-12).
- [x] No MCP server is active by default.
- [x] Adoption guide covers renaming the package, removing the demo and adjusting permissions.
- [x] README quick start runs tests on a clean clone in <= 3 commands (local snapshot; the published
      revision with M9 is checked after the merge, V-13). Later: the owner ran them on `d67b48e`; V-13 itself is an accepted limit.

## M10 Release v1.0.0

Acceptance criteria:

- [x] All v1.0.0 criteria below are met. Checked for the release commit `b97d2fd`; criterion 9 with two accepted limits
      ([M10 report](reports/M10-release.md), section 12).
- [x] Every scenario V-1 to V-14 in [verification.md](verification.md) has the result `PASSED` or
      `ACCEPTED LIMIT` (only the human accepts a limit). `NOT RUN` or `FAILED` blocks the release.
      Result: 12 `PASSED`, three of them against amended criteria; 2 `ACCEPTED LIMIT` (V-11, V-13; owner, 2026-12-27).
- [x] NFR-07: the human decides about the local time target; decided on 2026-12-25: less than 5 minutes
      ([ADR-0017](adr/0017-local-gate-time-target.md), [measurements](quality-gates.md#time-targets-nfr-07)). No test is removed or weakened for it.
- [x] `CHANGELOG.md` generated by `releasenote`, from `git log -z`. The limits that were accepted with
      Spec 002 ([ADR-0014](adr/0014-changelog-rendering-and-cli-policy.md)) are no failure; V-9 names them. Invalid messages reported on stderr are read and explained
      ([M10 report](reports/M10-release.md), section 7). The owner reads the section before the merge.
- [x] Tag `v1.0.0` created after human approval (2026-12-28, on `b97d2fd`).

## v1.0.0 acceptance criteria

1. CI green on `main` for `{windows, ubuntu} x {3.12, 3.13}`.
2. Demo core coverage >= 90% (line and branch); every hook has unit tests.
3. Ruff check and format pass; no unexplained `noqa`.
4. Docker image builds and runs as non-root in CI.
5. Zero secrets detected in full history.
6. Full CI passes with no repository secrets.
7. `CLAUDE.md` + `AGENTS.md` <= 200 lines combined.
8. Every subagent and skill documented with purpose, inputs, outputs and boundaries.
9. Manual verification scenarios executed, or accepted as a limit by the human, and recorded in
   `docs/verification.md` (clarified in Spec 004, P-4).
10. At least one demo feature completed the full `spec -> plan -> tasks -> PR -> review -> merge` cycle.
11. Tests run on a clean clone in <= 3 commands from the README.
12. LICENSE, CONTRIBUTING, SECURITY and at least five ADRs present.
