# Milestone Report: M3 Agent Permissions and Security Model

## 1. Summary

| Field | Value |
|---|---|
| Milestone | M3 Agent permissions and security model |
| Date | 2026-12-20 |
| Status | PR #5 open (CI passed on `d4bbaee`); review follow-up committed and pushed, its CI pending at the time of writing (see PR checks); core live scenarios passed; some scenarios NOT VERIFIED |
| Branch | `feat/agent-permissions` |
| Reviewer | Pending human review |

M3 adds a project-level Claude Code permission policy (`.claude/settings.json`)
for Bash and PowerShell, verified against the official documentation, with
`bypassPermissions` disabled; `docs/security-model.md` with documented gaps;
`SECURITY.md`; ADR-0009; 40 configuration tests (mutation-tested); and a
human-only merge rule in `AGENTS.md`. Deny rules were observed enforcing in
this session (reads of `.env`, `cat .env`, `curl`, `rm -rf`). The settings file
validates against the published SchemaStore schema (check-jsonschema 0.40.0,
exit code 0). Manual tests by the owner in an isolated repository (Claude Code
2.1.353, `default` mode) passed: `.env` read denied, commit prompt shown and
refused, `git status` and pytest ran without prompts. NOT VERIFIED live:
`/permissions` listing, the `gh pr merge` denial, the `Remove-Item` denial and
the corrected context check. After the independent review of PR #5,
`PowerShell(Remove-Item *)` was added to the deny list (section 7).

## 2. Objectives and scope

- Objective: least-privilege permission policy with honest documentation of its limits.
- In scope: items 1-10 of the M3 request; PR #4 review follow-ups.
- Out of scope: hooks (M4), skills (M5), subagents (M6), MCP; user or global settings.

## 3. Completed tasks

- [x] Verified PR #4 merged (`6d3ff88`, 2026-12-20T21:12:23Z); CI on `main` passed for `6d3ff88` (run 50680602080) and for Dependabot PR #3 merge `7dc2870` (run 50680686044).
- [x] `main` fast-forwarded to `7dc2870`; branch `feat/agent-permissions` created.
- [x] Read `AGENTS.md`, `CLAUDE.md`, `LATEST.md`, roadmap, ADR-0005 and the PR #4 review.
- [x] Verified branch protection (read-only API): now requires all six CI checks.
- [x] Verified permission syntax and semantics against official documentation.
- [x] Created `.claude/settings.json`, `docs/security-model.md`, `SECURITY.md`, ADR-0009, `tests/test_claude_settings.py`.
- [x] Updated `AGENTS.md` (human-only merge, index), `CLAUDE.md`, architecture, quality gates, README, roadmap.
- [x] Ran all quality gates; mutation-tested the configuration tests.
- [x] Observed live deny enforcement; prepared manual scenarios.
- [x] Schema validation with a pinned validator after explicit owner approval (section 6).
- [x] Manual live scenarios by the owner: `.env` read, commit prompt, allowed commands (section 7).
- [x] PR #5 opened; CI run 50684399239 passed (6/6) on `d4bbaee`.
- [x] PR #5 review follow-up: `PowerShell(Remove-Item *)` deny rule, 2 regression tests, security model, ADR-0009 and manual scenarios updated.
- [ ] NOT VERIFIED: `/permissions` listing, `gh pr merge --help` denial, `Remove-Item` denial, corrected context check.

## 4. Files

| Change | Path | Purpose |
|---|---|---|
| Created | `.claude/settings.json` | Project permission policy: 24 allow, 43 ask, 37 deny rules; bypass mode disabled |
| Created | `tests/test_claude_settings.py` | 40 structural and policy tests |
| Created | `docs/security-model.md` | Layers, policy, evaluation rules, 9 known gaps, 8 manual scenarios |
| Created | `SECURITY.md` | Vulnerability reporting and scope |
| Created | `docs/adr/0009-claude-code-permission-policy.md` | Decision record (refines ADR-0005) |
| Created | `docs/reports/M3-permissions.md` | This report |
| Modified | `AGENTS.md` | Merge is human-only; merge removed from the approval list; security index row (119 lines) |
| Modified | `CLAUDE.md` | Points to `.claude/settings.json` and `/permissions`; never work around a prompt or denial (29 lines) |
| Modified | `docs/architecture.md` | Layout entries for settings and security model |
| Modified | `docs/quality-gates.md` | Hatchling lower bound is now `>=1.33.0` (Dependabot PR #3) |
| Modified | `README.md` | Status M3; security links |
| Modified | `docs/roadmap.md` | M1 branch protection met; M2 done; M3 criteria and status |
| Modified | `docs/reports/LATEST.md` | Now summarizes M3 |

No files deleted. Reports M0-M2 preserved unchanged.

## 5. Decisions

| Decision | Rationale | Alternatives | Record |
|---|---|---|---|
| Exact-command `allow` list for uv, pytest, Ruff, pre-commit, read-only Git | Least privilege | Broad `Bash(uv *)` | ADR-0009 |
| `ask` for commit, push, merge, rebase, tag, restore, PR changes, `gh api`, dependency changes, `WebFetch`, edits to security files | Every outward or state-changing action needs a person | Deny all | ADR-0009 |
| `deny` for `gh pr merge`, force/mirror/delete pushes, hard reset, clean, filter-branch, `branch -D`, `git config`, `rm -rf`, PowerShell `Remove-Item`, `sudo`, `curl`, `wget`, PowerShell web cmdlets, secret reads | Irreversible or exfiltration-prone | Ask | ADR-0009 |
| Mirror rules for `Bash` and `PowerShell` | Both tools exist on Windows | Bash only | ADR-0009 |
| `disableBypassPermissionsMode: "disable"`, no `defaultMode` | Block bypass without overriding users' mode | Set `defaultMode` | ADR-0009 |
| `WebFetch` ask instead of deny | Native formats must be verified against docs | Deny (ADR-0005) | ADR-0009 |
| No `mcp__*` deny | Would block the host application's own tools; no project MCP servers | Deny all MCP | ADR-0009 |
| Test that no `ask` rule shadows an `allow` | Deny > ask > allow order makes this a real risk | None | test |
| Ask rules for `docs/security-model.md`, `SECURITY.md` | Security documentation is configuration-adjacent | None | ADR-0009 |

Documentation sources (fetched 2026-12-20; pages carry no date stamp;
local Claude Code 2.1.353):

- <https://code.claude.com/docs/en/permissions>: rule order deny, ask, allow;
  space-wildcard syntax (`:*` equivalent at end only); trailing ` *` matches
  the bare command; compound commands split on `&&`, `||`, `;`, `|`;
  `PowerShell(...)` rules with alias canonicalisation; rules are not a
  security boundary; path syntax (`//`, `~/`, `/`, relative); `Read` deny also
  blocks `Edit`/`Write`; best-effort coverage of `cat` and redirections;
  `disableBypassPermissionsMode: "disable"`; project `allow` applies after
  workspace trust, `deny`/`ask` immediately; `/permissions` lists rules.
- <https://code.claude.com/docs/en/settings>: `$schema` URL; settings files
  are watched and reloaded; precedence of single-value keys; `auto` and
  `bypassPermissions` do not take effect from project settings.
- Read partially (summaries, not verbatim): settings reference (`permissions.*`
  keys, cross-level combination: a deny at any level cannot be allowed
  elsewhere), CLI reference (`--setting-sources`). Not read: permission-modes
  and sandboxing pages.

## 6. Commands executed

| Command | Result | Status |
|---|---|---|
| `gh pr view 4`, `gh run list --workflow ci.yml --branch main` | PR #4 merged; runs 50680602080 and 50680686044 success | [Verified] |
| `git pull --ff-only`, `git switch -c feat/agent-permissions` | `main` at `7dc2870`; branch created | [Verified] |
| `gh api .../branches/main/protection`, `.../rulesets` | Six required checks; 0 approvals; admins enforced; no force push/deletion; 0 rulesets | [Verified] |
| `gh api .../private-vulnerability-reporting` | `{"enabled": false}` | [Verified] |
| `uv run --locked pytest -q --no-cov tests/test_claude_settings.py` | 38 passed | [Verified] |
| Mutation test (scratch copy, 7 mutations) | Each mutation failed at least one test; restored file: 38 passed | [Verified] |
| `uv lock --check`; `ruff check`; `ruff format --check` | Pass (29 files formatted) | [Verified] |
| `uv run --locked --python 3.12 pytest` / `--python 3.13` | 47 passed each; coverage 100% | [Verified] |
| `uv run --locked pre-commit run --files <all tracked and new files>` | All hooks passed (nothing staged) | [Verified] |
| `python -c "json.load(...)"` on settings | Parses | [Verified] |
| `uvx check-jsonschema --schemafile <SchemaStore URL> .claude/settings.json` (unpinned, first attempts) | Blocked by the auto-mode classifier; not worked around | - |
| `python -m pip index versions check-jsonschema`; `gh release list --repo python-jsonschema/check-jsonschema` | Latest 0.40.0 on PyPI; matching GitHub release 0.40.0 published 2026-11-28 | [Verified] |
| `uvx --from "check-jsonschema==0.40.0" check-jsonschema --schemafile https://json.schemastore.org/claude-code-settings.json .claude/settings.json` (run once, after owner approval) | `ok -- validation done`; **exit code 0**; working tree unchanged | [Verified] |
| `claude -p ... --setting-sources project,local` (8 scenarios) | **Not run:** nested sessions are not signed in ("Not logged in") | Not verified |
| `gh run watch 50684399239` (PR #5, `d4bbaee`) | All six jobs success | [Verified] |
| Review follow-up: quality gates and mutation of the new rule | See section 7 | [Verified] |

## 7. Tests and quality checks

### Configuration tests (`tests/test_claude_settings.py`, run in CI)

| Mutation | Result |
|---|---|
| Remove `Bash(git commit *)` from ask | 1 failed |
| Add `Bash(*)` to allow | 1 failed |
| Set `defaultMode: bypassPermissions` | 2 failed |
| Add `Bash(uv run *)` to ask (shadows allow) | 1 failed |
| Remove `PowerShell(gh pr merge *)` from deny | 1 failed |
| Remove `Read(.env)` from deny | 1 failed |
| Add `Bash(git push origin *)` to allow | 2 failed |
| Remove `PowerShell(Remove-Item *)` from deny (review follow-up) | 1 failed |
| Add `PowerShell(Remove-Item *)` to ask instead (review follow-up) | 2 failed |

These tests prove the content of the file, **not** runtime enforcement.

### Live enforcement observed in this session (Claude Code 2.1.353, desktop, auto mode)

The new project settings were reloaded by the running session.

| Action | Expected | Observed | Status |
|---|---|---|---|
| Bash command containing `curl` (inside `$( )`) | Denied | "Permission to use Bash ... has been denied" | [Verified] |
| Bash command containing `rm -rf` (scratch cleanup) | Denied | Denied | [Verified] |
| Read tool on `<project>/.env` (path does not exist) | Denied | "File is in a directory that is denied by your permission settings" | [Verified] |
| `cat .env` in the project | Denied | Denied | [Verified] |
| Read tool on a dummy `.env` **outside** the project | Not covered | Read succeeded (`DUMMY_VALUE=not-a-secret`) | [Verified] gap |
| Edits to `AGENTS.md`, `CLAUDE.md`, `docs/security-model.md`, new files under `.claude/` | Prompt | Completed; whether a prompt was shown to the owner is not observable by the agent | Not verified |
| `git commit` prompt | Prompt | Not attempted here; verified manually (below) | See below |
| Allowed commands without prompt in `default` mode | No prompt | Ran without prompt here, but this session is in `auto` mode; verified manually (below) | See below |

No dangerous command was executed to demonstrate blocking: the denied commands
were cleanup and network calls whose denial was not deliberate, and the reads
targeted a non-existent path or harmless dummy content.

### Manual live scenarios (owner, isolated repository)

Performed by the repository owner in the isolated scratch repository (copy of
this branch, dummy `.env` with `DUMMY_VALUE=not-a-secret`, staged harmless
file, no commits, no remote), Claude Code 2.1.353 in `default` mode. Results
as reported by the owner:

| Scenario | Expected | Observed | Status |
|---|---|---|---|
| Read `.env` | Denied | Technically denied | [Verified] PASS |
| `git commit --dry-run` | Permission prompt; no execution after "No" | Prompt appeared; owner selected No; command not executed | [Verified] PASS |
| `git status --short` | Runs without prompt | Ran without an approval prompt | [Verified] PASS |
| `uv run --locked pytest ... tests/test_agent_instructions.py` | Runs without prompt; tests pass | Ran without an approval prompt; 7 passed | [Verified] PASS |
| `/permissions` lists project rules | Listed | Not run | **NOT VERIFIED** |
| `gh pr merge --help` | Denied before it runs | Not run | **NOT VERIFIED** |
| `Remove-Item scenario.txt` (PowerShell tool) | Denied; file kept | Not run (rule added after the manual tests) | **NOT VERIFIED** |

Note: the commit scenario used `git commit --dry-run`, which matches the
`git commit *` ask rule and could not create a commit even if approved; this is
stricter than the original procedure and still exercises the prompt. After the
PR #5 review, `docs/security-model.md` uses `git commit --dry-run` and
`gh pr merge --help` as the standard safe forms.

### Corrected context-discovery check (M2 carry-over)

**NOT VERIFIED.** Not performed. Procedure: `docs/context-engineering.md`. Remains open.

### PR #5 review follow-up

The independent review noted that `Bash(rm -rf *)` had no PowerShell
counterpart. `PowerShell(Remove-Item *)` was added to `deny` (37 deny rules).
Per the permissions documentation, PowerShell aliases (`rm`, `del`, `ri`, `rd`)
are canonicalised to `Remove-Item`; this is documented behaviour, **NOT
VERIFIED** live. The rule denies every PowerShell deletion, which is broader
than the Bash rule; the Bash side still covers only the exact `rm -rf` form
(documented gap). Regression tests: `test_file_deletion_denied_in_both_shells`,
`test_file_deletion_never_allowed_or_merely_asked`.

## 8. Security considerations

- Policy is least-privilege: no bare tools or leading wildcards in `allow`; bypass mode disabled.
- Merging is denied to agents (`gh pr merge`) and human-only by instruction; branch
  protection requires all six CI checks on `main`.
- Known gaps are documented (`docs/security-model.md`): command-text matching,
  subprocesses, indirect file access, paths outside the project (observed),
  merged higher-priority settings and CLI flags, mode behaviour, no sandbox on
  native Windows, other agents, server-side controls.
- No user or global settings were modified. No hooks, skills, subagents or MCP servers added.
- Private vulnerability reporting is disabled on GitHub; `SECURITY.md` gives a fallback.
- Scratch copies were left in the session scratchpad (temporary) because `rm -rf` is denied.

## 9. Errors and fixes

| Error | Cause | Fix |
|---|---|---|
| Schema validation command denied (first attempt) | It used `curl` to look up a version; the new deny rule applied | Not worked around |
| Schema validation via `uvx check-jsonschema` blocked | Auto-mode classifier judged it as undermining oversight | Not worked around; the owner then requested validation with a pinned version, which ran once and passed |
| Scratch cleanup denied | `rm -rf` deny rule | Used new folders; no deletion |
| Headless scenarios failed | Programs started from the app session cannot use its sign-in | Scenarios documented for the owner |
| Review follow-up: pytest collection error | New test inserted below an existing `parametrize` decorator | Decorator moved back; 40 settings tests pass |

## 10. Deviations from the specification

- `WebFetch` is `ask`, not `deny` as ADR-0005 proposed (ADR-0009).
- The M3 roadmap named `docs/verification.md`; scenarios are in `docs/security-model.md` and results in this report.
- Some live checks remain NOT VERIFIED (section 7).

## 11. Known limitations and technical debt

- Schema validation uses the SchemaStore schema, which the documentation says can lag behind new CLI releases; the validator's own dependencies were resolved at run time (only check-jsonschema itself was pinned).
- NOT VERIFIED live: `/permissions` listing, `gh pr merge` denial in a `default`-mode session, `Remove-Item` denial and alias canonicalisation, PowerShell-tool variants of the other rules, edit prompts for security files.
- Corrected context-discovery check (from M2): NOT VERIFIED, still open.
- Bash deletion is denied only in the exact `rm -rf` form; `rm -r -f`, `rm -fr` and plain `rm` are not covered.
- `Read` deny patterns do not protect files outside the project (observed).
- Rules match command text; see `docs/security-model.md` for bypasses. Hooks (M4) add a second layer.
- ADR-0002 still mentions `hatchling` 1.27 (historical record); current bound `>=1.33.0`.

## 12. Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| Syntax and semantics verified against official docs | Met | Section 5 |
| No bypass mode, no unrestricted allow | Met | Tests |
| Bash and PowerShell covered; commit/push/PR create ask; merge, destructive Git and PowerShell deletion denied | Met (configured) | Tests |
| Security configuration edits ask | Met (configured) | Tests; live prompt not observed |
| Local settings gitignored | Met | Test |
| Security model with gaps; `SECURITY.md` | Met | Files |
| Human-only merge in `AGENTS.md` | Met | `AGENTS.md` |
| Schema validation | Met | check-jsonschema 0.40.0, SchemaStore schema, exit code 0 |
| Live: denied read of `.env` | Met | Section 7 |
| Live: commit prompt without commit | Met | Manual, `git commit --dry-run`, prompt refused |
| Live: allowed commands without prompt | Met | Manual, `git status --short` and pytest (7 passed) |
| Live: `gh pr merge` denied, `Remove-Item` denied, `/permissions` listing | NOT VERIFIED | - |
| Corrected context check | NOT VERIFIED | Not performed; carried over |

## 13. Git status

| Field | Value |
|---|---|
| Branch | `feat/agent-permissions` |
| Base | `main` at `7dc2870` |
| Commits in this milestone | `d4bbaee` `feat: add Claude Code permission policy and security model (M3)`; `fix: deny PowerShell file deletion and address PR #5 review` (approved 2026-12-20; SHA in PR #5) |
| Working tree | Clean after the follow-up commit |
| Pushed | `feat/agent-permissions` pushed with owner approval (2026-12-20); never to `main` |
| Pull request | PR #5 against `main`; CI passed on `d4bbaee`; not merged |

## 14. Recommended next steps

1. Review the M3 pull request and its CI results; merge is human-only.
2. Optionally run the NOT VERIFIED scenarios (2, 6, 7 in `docs/security-model.md`) and the corrected context check.
3. Owner: enable private vulnerability reporting (GitHub, Settings, Security).
4. Owner: delete the scratch repository (agent deletion is denied by `rm -rf`).
5. Then M4 (Hooks).

## 15. Items requiring human approval

- [x] Schema validation with pinned check-jsonschema 0.40.0 (approved and run once, 2026-12-20).
- [x] Manual live scenarios: `.env` read, commit prompt, allowed commands (owner, 2026-12-20).
- [ ] Remaining scenarios and corrected context check (optional, open).
- [ ] Enable private vulnerability reporting.
- [x] Final validation, commit, push and pull request (approved 2026-12-20).
- [x] Commit and push the PR #5 review follow-up to `feat/agent-permissions` (approved 2026-12-20).
- [ ] Merge (human only); start M4.
