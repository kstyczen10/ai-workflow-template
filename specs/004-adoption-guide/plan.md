# Plan 004: Optional MCP example and adoption guide

- Status: Implemented
- Feature: 004-adoption-guide
- Spec: [spec.md](spec.md)

## Approach

M9 is documentation, one inactive example, one stricter permission rule and tests that keep them
true. The application, dependencies, hooks, subagents, skills and CI do not change (REQ-10).

1. Tests first, for the MCP policy and the documents. They must fail.
2. The example, the rule and `docs/mcp.md` (REQ-1, REQ-2, REQ-3, REQ-12, REQ-13).
3. The adoption guide, then two rehearsals in scratch copies. The guide is corrected until it can be
   followed literally (REQ-4, REQ-5, REQ-6).
4. `CONTRIBUTING.md`, README, `docs/verification.md`, time targets (REQ-7, REQ-8, REQ-9, REQ-14).
5. Review, report, H3 (REQ-11).

**No live MCP server (REQ-2).** No step starts a session with the example. `claude mcp list` is not used,
because it contacts the servers it lists. Test sessions use `--strict-mcp-config` with an empty
server list, and their start message must show `mcp_servers []`.

## Changes

| File | Change | Requirements |
|---|---|---|
| `.mcp.example.json` | create, exactly as in the spec | REQ-1 |
| `docs/mcp.md` | create | REQ-3, REQ-12 |
| `docs/customization.md` | create | REQ-4, REQ-5, REQ-6 |
| `CONTRIBUTING.md` | create | REQ-7 |
| `docs/verification.md` | create: V-1 to V-14 with steps, criterion, `NOT RUN` | REQ-9 |
| `README.md` | rewrite | REQ-8 |
| `.claude/settings.json` | add one line to `ask`: `Edit(.mcp.json)` | REQ-13 |
| `tests/framework/test_hook_registration.py` | add the rule to `APPROVED_ADDITIONS`; the M3 hash stays | REQ-13 |
| `tests/test_claude_settings.py` | add the rule to the list of edits that must ask | REQ-13 |
| `tests/framework/test_mcp_policy.py` | create; stays in adapted projects | REQ-1, REQ-2, REQ-3, REQ-12 |
| `tests/test_links.py` | create after review round 1; links and anchors of all documents; stays in adapted projects | REQ-4, REQ-7 |
| `tests/test_adoption_docs.py` | create; deleted by adopters before the first change of a name (review round 1) | REQ-5, REQ-7, REQ-8, REQ-9, REQ-14 |
| `tests/framework/test_agents.py` | accept the M9 review reports | REQ-11 |
| `docs/security-model.md` | the rule, its measured limits, MCP as a known gap, link to `docs/mcp.md` | REQ-12, REQ-13 |
| `docs/quality-gates.md` | time targets and measurements; the Docker check is already required | REQ-14 |
| `docs/architecture.md` | layout: new files; `tests/unit/, integration/` corrected to the real folders | REQ-10 |
| `docs/requirements.md` | FR-09 and FR-10 link to the documents; NFR-07 text unchanged | REQ-14 |
| `AGENTS.md`, `CLAUDE.md` | index rows for the new documents; "MCP is not configured" becomes a link. 160 lines now, limit 200 | REQ-10 |
| `docs/roadmap.md` | M9 status; M10 gets the scenario results and the NFR-07 decision as criteria | REQ-9, REQ-14 |
| `docs/adr/0016-optional-mcp-policy.md` | `Accepted` after H2 | REQ-11 |
| `docs/reports/` | M9 report, reviews, `LATEST.md` | REQ-11 |

## Decisions

- MCP policy: `docs/adr/0016-optional-mcp-policy.md`. It extends ADR-0009 by one rule; no older ADR is changed.
- Rename checklist instead of a script, and the documents' structure: no ADR needed (Q-4).

Decided by the human at H2:

- P-1: The terms of the example server. New since H1: Microsoft's terms of use limit the service to
  personal and non-commercial use "unless otherwise specified", while its FAQ allows use in one's own
  agents. Using the server means accepting the terms. Recommended: keep the server and print this
  notice next to the example. M9 does not connect, so nothing is accepted now. Alternative: a
  placeholder address.
- P-2: Limits of the rule. By itself it does not stop redirects, `tee`, `cp` or scripts (measured, ADR-0016).
  Measured later in T-5: for the real file name, Claude Code's own protection also stops the first three, not scripts.
  Recommended: accept and document this; the policy test finds the file afterwards. Alternative:
  extend `guard_shell.py` in a separate change with its own tests.
- P-3: Reviewers need to see the sensitive files of this change. Recommended: approve
  `.claude/settings.json`, `.mcp.example.json` (if it is classified as sensitive), `AGENTS.md`, `CLAUDE.md`
  and `docs/security-model.md` for the review packet. Only these files; no credentials and no personal
  configuration such as `.claude/settings.local.json` or `CLAUDE.local.md` (H2).
- P-4: Release rule for M10. Recommended: every scenario needs `PASSED` or your dated `ACCEPTED LIMIT`;
  anything else blocks v1.0.0.

### Content of `docs/mcp.md`

1. State: nothing is active, and which protections do not cover MCP.
2. Data: what a server receives.
   - Documented: the arguments the model chooses, requests that list tools, prompts and resources,
     and client capabilities; for local servers also the project path.
   - Not documented: whether anything else is sent; what the example server logs.
   - Never in a query: credentials, personal data, customer data, unpublished code.
   - Results stay on the machine as plain text in Claude Code's transcripts (30 days by default).
3. Trust boundaries:

   | Boundary | Risk | What to do |
   |---|---|---|
   | Operator of a remote server | Sees queries, can change tools and answers | Choose an operator you trust; read terms and privacy statement |
   | Local server | Runs with your user rights, outside rules and hooks | Read the code, pin the version, no package runner with "latest" |
   | Returned text | Can contain instructions | Treat as data; review every action that follows |
   | Tools that write | Bypass rules for `git` and `gh` | Read-only mode, narrow tokens, `deny` for write tools |
   | Other sources (own settings, plugins, connectors) | Not visible in this repository | `/mcp` shows them; `--strict-mcp-config` leaves them out |
   | Non-interactive sessions | Load `.mcp.json` without asking | `disabledMcpjsonServers` or `--strict-mcp-config` |

4. Terms of the example server, with the limits on commercial use (P-1), then: try it for one session.
5. Share a server with a team: pull request, review, the test to change.
6. Secrets: `${NAME}` in the file, value outside it; missing variables, and the credential variables that
   are read as empty in `url` and `headers`.
7. Permission rules: one tool in `allow` after review, `mcp__server` in `deny`, why `mcp__*` in `allow` does nothing.
8. Switch off and reset approvals.

### Time targets (NFR-07)

| Target | Measured | State |
|---|---|---|
| Hooks < 2 s | checked by tests in CI | met |
| Local full gate < 30 s | tests alone 122 s on Windows (2026-12-24, 1308 tests) | **not met** |
| CI < 5 min | 278 s on `main`, 182 s on the last pull request run; 491 s once because of waiting for machines | met, with a documented exception |

The table goes to `docs/quality-gates.md` with the reason: most of the time is spent in tests that start Git
and the hooks as real processes. This reason is checked with `pytest --durations` before it is written.
Parallel test runs would need a new dependency or a second command, so that choice is left to M10.

## Test strategy

| AC | How it is checked |
|---|---|
| AC-1 | `test_mcp_policy.py`: exact keys, one server, `http`, `https`, no forbidden field; changed copies with a token, a `command` or a second server must fail |
| AC-2 | `test_mcp_policy.py`: no `.mcp.json` in the working tree, no approving key, no `allow` for `mcp__`, no server in agents or skills; each check has a failing synthetic case. By hand: `claude mcp get` with an empty `CLAUDE_CONFIG_DIR` in a clean clone, and the control copy with `https://mcp.invalid/mcp` |
| AC-3 | `test_mcp_policy.py`: commands name the example file, JSON blocks parse; topics by review |
| AC-4 | Rehearsal A: demo replaced by the package `acme_notes` (distribution `acme-notes`), Docker dropped. Rehearsal B: package renamed to `changenote`, Docker kept. All commands of `AGENTS.md` pass in both. Both are repeated on the completed implementation (H2). Image of B: NOT VERIFIED |
| AC-5 | `test_adoption_docs.py`: tracked files with the demo's or the owner's name equal the files covered by the guide's table; a synthetic extra file must fail. After A, a search finds only history |
| AC-6 | The guide's example rule in copy A; settings tests and schema check; review of the text |
| AC-7 | `test_links.py`; topics by review |
| AC-8 | `test_adoption_docs.py` counts the commands. By hand: the exact commands in an empty folder with an empty `UV_CACHE_DIR`, with time; once for a local snapshot with M9 and once for the published `main` without it, reported separately (H2) |
| AC-9 | `test_adoption_docs.py`: V-1 to V-14 once each, no empty criterion, allowed results only |
| AC-10 | `git diff main` for the protected paths; all gates; line budget; coverage 100% as before |
| AC-11 | `test_agents.py`; ADR status; report sections |
| AC-12 | `test_mcp_policy.py`: both sections exist and come before the first command with `--mcp-config`; content by the security reviewer |
| AC-13 | Hash test with the one approved addition; the measured table of ADR-0016 repeated with the final settings, and the real file name with an empty server list, which must not be created |
| AC-14 | `test_adoption_docs.py`: the table has the three targets of NFR-07; `git diff` shows no removed test or changed threshold |

The scratch copies contain no secret and have no remote. Test sessions with Claude Code use the smallest
useful set of tools and count against your usage.

## Risks and rollback

- A rehearsal finds a place where the template cannot be adapted without changing a protected file, such as
  a hook. Then the work stops and you are asked; the guide will not describe a workaround.
- Documents contradict each other. All statements about MCP, the quick start, Docker checks and test
  folders are searched once at the end, and the reviewers get the spec as context.
- The policy test is an obstacle for teams that use MCP. The guide says exactly which test to change.
- Rollback: revert the squash commit. Nothing outside the repository changes, and no account, agreement or
  installation is involved.

## Approval

- Status set to `Implemented` on 2026-12-25 with the owner's permission (M10 plan, Q-7). The content did not change.
- Approved by Krystian Styczeń, 2026-12-24: "I approve H2, Plan 004, the task breakdown, ADR-0016, and decisions P-1 through P-4 as recommended." with these clarifications:
  - "Keep the Microsoft Learn MCP example optional and explicitly document its terms, including commercial-use limitations." (P-1, spec REQ-1)
  - "Correct the missing environment variable description in the specification, including documented exceptions for credential variables." (spec, edge cases)
  - "Avoid absolute guarantees about permission enforcement. Document the verified scope and limitations." (ADR-0016)
  - "Approve only the explicitly listed files for reviewer access, without credentials or personal configuration." (P-3)
  - "Repeat both adoption rehearsals against the completed M9 implementation." (AC-4, T-15)
  - "Distinguish testing a local snapshot from testing the published GitHub revision in the quick-start verification." (AC-8, T-13)
  - "Align M10 acceptance criteria with the previously approved limitations of Spec 002." (V-9, roadmap)
  - The same message says: "Do not connect to any live MCP server, weaken existing controls, commit, push, or open a pull request."
