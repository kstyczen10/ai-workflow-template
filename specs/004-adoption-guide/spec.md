# Spec 004: Optional MCP example and adoption guide

- Status: Implemented
- Feature: 004-adoption-guide
- Owner: Krystian Styczeń
- Related: M9 (roadmap), FR-09, FR-10, NFR-02, NFR-04, NFR-07, ADR-0003, ADR-0005, ADR-0008, ADR-0009, ADR-0010, ADR-0015, ADR-0016

## Problem

The template works, but nobody is told how to make it their own. The demo's name is in the
project configuration, CI, the Docker files, the agent rules and one reviewer. A developer
who misses one place gets a failing gate or, worse, a rule that protects nothing. MCP is
promised as an optional example (FR-09) and is missing. It is also risky: the hooks do not
see MCP tools, and an MCP tool can do what a shell rule forbids.

## Goals

- A developer can turn a copy of the template into their own project by following one
  document, and all gates pass at the end.
- An MCP example exists that does nothing until a person starts it on purpose.
- A visitor runs the tests from the README with at most three commands, including the clone.
- Every open manual check is listed in one place, ready for M10.

## Non-goals

- A rename script, a project generator (Copier, Cookiecutter) or a setup skill.
- Starting, recommending or testing third-party MCP servers beyond the one example.
- Guides for other languages or CI systems; the guide only says which parts depend on Python.
- Running the M10 scenarios, `CHANGELOG.md`, the version number, the tag.
- Any change to `releasenote`, dependencies, hooks, subagents, skills or CI.

## Requirements

- REQ-1: `.mcp.example.json` is a valid example in the documented format. It contains no
  credential, starts no local program and names one server that needs no account. The terms of
  that server, including their limits on commercial use, are documented next to the example.
- REQ-2: No MCP server is active by default. The repository has no `.mcp.json`, and no
  committed file approves or starts a server. M9 connects to no live MCP server, neither in
  tests nor by hand.
- REQ-3: `docs/mcp.md` explains how to try the example for one session, how to share a server
  with a team, how to pass a secret, how to limit tools with permission rules, how to switch
  a server off, and which protections of this template do **not** cover MCP.
- REQ-4: `docs/customization.md` describes adoption in order: create the repository, rename the
  package, replace the demo, decide about Docker, reset project documents, adjust agent rules
  and permissions, configure GitHub, verify. Each step ends with a check.
- REQ-5: The guide names every file that contains the demo's name or the owner's identity and
  says for each: change, delete or keep as history.
- REQ-6: The guide explains safe permission changes: what each list means, how to add a
  command, what must stay denied, where personal rules belong, what each layer cannot do, and
  how to test a rule without harm.
- REQ-7: `CONTRIBUTING.md` covers setup, branches and commits, the gates, when a spec or ADR is
  needed, rules for AI-assisted changes, review and merge, and security reports. It links to
  existing documents instead of repeating them.
- REQ-8: The README is final: purpose, features with links, a quick start of at most three
  commands from nothing to passing tests, how to adopt the template, how to use Claude Code
  with it, limits, and all documents.
- REQ-9: `docs/verification.md` lists every open manual scenario with its origin, steps,
  acceptance criterion and an empty result. All of them are carried into M10, and M9 marks
  none of them as passed.
- REQ-10: Existing gates, thresholds and approval rules stay as they are, except for changes
  approved in the open questions. `AGENTS.md` and `CLAUDE.md` stay within 200 lines together.
- REQ-11: The three subagents review the change, an ADR records the MCP policy, and the M9
  report records results and everything NOT VERIFIED.
- REQ-12: `docs/mcp.md` explains which data can leave the machine through an MCP server, what
  must never be sent, and every trust boundary: who runs the server, what a local server
  may do, why returned text is untrusted, and which configuration this repository does not control.
- REQ-13: One `ask` rule covers edits of `.mcp.json`. Its real scope is tested, and its limits are
  documented next to the rule.
- REQ-14: The difference between NFR-07 and the measured times is documented with numbers. No test,
  threshold or check is removed, skipped or weakened because of it.

## Acceptance criteria

- AC-1 (REQ-1): A test parses the example and checks: only the key `mcpServers`; exactly the
  approved server; `type` is `http`; the URL is `https`; no `command`, `args`, `env`,
  `headers`, `headersHelper` or `oauth`. The report names the documentation pages and the date.
- AC-2 (REQ-2): A test fails if `.mcp.json` is tracked, if committed settings contain
  `enableAllProjectMcpServers`, `enabledMcpjsonServers` or an `allow` rule for `mcp__`, or if a
  subagent or skill configures a server. In a clean clone with an empty, separate Claude Code
  configuration, `claude mcp get microsoft-learn` finds no server. A control copy with an
  unreachable address (`https://mcp.invalid/mcp`) in `.mcp.json` is found and reported as pending
  approval. `claude mcp list` is not used, because it contacts the servers that it lists.
- AC-3 (REQ-3): `docs/mcp.md` covers every topic of REQ-3. A test checks that its commands name
  the real example file and that its JSON blocks are valid.
- AC-4 (REQ-4): The guide is followed literally in two scratch copies, one that replaces the
  demo and drops Docker, and one that renames the package and keeps Docker. In both, all
  local gates of `AGENTS.md` pass. Both rehearsals are repeated from the start on the completed
  implementation, after the last review fix. Commands and results are in the report. The image of the
  second copy cannot be built locally and is marked NOT VERIFIED.
- AC-5 (REQ-5): A test compares the guide's list with the tracked files that contain the
  demo's name and fails if one is missing. After the first rehearsal, a search for the name
  finds only files that the guide calls history.
- AC-6 (REQ-6): The guide covers every topic of REQ-6. Its example rule is added in a scratch
  copy, and the settings tests and the schema check pass there. It contains no unrestricted
  wildcard and never suggests `bypassPermissions` or disabling a hook as a solution.
- AC-7 (REQ-7): `CONTRIBUTING.md` covers every topic of REQ-7, and all its links resolve.
- AC-8 (REQ-8): A test counts the commands of the quick start and fails above three. The exact
  commands run in an empty folder with an empty uv cache; time and result are in the report. The
  report keeps two results apart: a clone of a local snapshot with the M9 changes, and a clone of
  the published GitHub revision, which does not contain M9 until the merge. The commands of the new
  README against a published revision with M9 stay NOT VERIFIED until then (V-13).
- AC-9 (REQ-9): `docs/verification.md` contains every scenario of the list below, each with
  an origin, steps, a "passes when" criterion and the result `NOT RUN`. The M10 section of the
  roadmap requires a result for each.
- AC-10 (REQ-10): The diff leaves `src/`, `uv.lock`, `pyproject.toml`, `.github/`,
  `.claude/hooks/`, `.claude/agents/`, `.claude/skills/` and `.pre-commit-config.yaml` unchanged.
  All gates pass, and the line-budget test passes.
- AC-11 (REQ-11): Three valid review reports are stored, the ADR is accepted at H2, and the M9
  report has all sections of the template.
- AC-12 (REQ-12): `docs/mcp.md` has one section on data and one on trust boundaries that cover every
  topic of REQ-12, before the first command that starts a server. What the documentation of
  Claude Code or of the example server does not state is named as unknown.
- AC-13 (REQ-13): The rule is `Edit(.mcp.json)`; the hash test proves that all other permissions are
  unchanged. A recorded test shows which ways of writing the file the rule stops and which not,
  and `docs/security-model.md` lists both.
- AC-14 (REQ-14): `docs/quality-gates.md` compares each target of NFR-07 with measured times, dates and
  machines, and the roadmap lists the open decision under M10. The text of NFR-07 and all tests
  and thresholds are unchanged.

## Edge cases

- Non-interactive runs (`claude -p`) load servers of a project's `.mcp.json` without asking.
  A copied example file is therefore active there at once.
- An environment variable in `.mcp.json` that is not set and has no default: the server still
  loads, the text `${NAME}` stays as it is, and Claude Code shows a warning. A variable set to an
  empty text counts as set, so a default is not used.
- Exception, documented for `url` and `headers` of remote servers: certain credential variables
  (for example `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, `AWS_BEARER_TOKEN_BEDROCK`,
  `HTTPS_PROXY`, `NPM_TOKEN`) are read as empty, whether they are set or not, and their default is
  ignored without a warning. `ANTHROPIC_BASE_URL` and other names, such as `API_KEY`, are
  expanded. The documentation does not state this exception for `env` of local servers.
- `mcp__*` in an `allow` list approves nothing; in `deny` it blocks every server, including
  those of the person's own account.
- A server from a person's own settings, a plugin or a claude.ai connector is not controlled
  by this repository. "No active server" means: none comes from the template.
- The new package name contains a hyphen: the distribution name and the import name differ.
- The new project has runtime dependencies: `.dockerignore`, the Dockerfile and the purity
  tests of the demo no longer fit.
- After the rename, the lockfile is out of date until `uv lock` has run.
- History files (reports, old specs, ADRs) keep the old name on purpose, or are deleted together.
- The repository is created with "Use this template": history, branch protection, secrets and
  security settings are not part of the new repository.

## Open questions

None open. The human accepted every recommendation below at H1 (2026-12-24).

- Q-1: Which server is in the example? Recommended: the Microsoft Learn documentation server
  (`https://learn.microsoft.com/api/mcp`): HTTP, no authentication and no charge according to
  its documentation, so there is no secret and no local program. Alternatives: a placeholder
  address (safest, but shows nothing working), or GitHub's server. The last needs a token and
  offers write access that the `gh pr merge` rule and the hooks do not see.
- Q-2: How is the example started? Recommended: for one session with
  `claude --strict-mcp-config --mcp-config .mcp.example.json`. Copying it to `.mcp.json` is
  described as a second, deliberate team decision through a pull request.
- Q-3: Permissions. In `acceptEdits` mode an agent could create `.mcp.json`; whether Claude Code
  itself protects that name is not verified. Recommended: add one `ask` rule,
  `Edit(.mcp.json)`, and update the hash test. It only makes the policy stricter.
  Alternative: change no permission and rely on the test of AC-2 and on review.
- Q-4: Rename by hand or by script? Recommended: a checklist that a test keeps complete and
  that is rehearsed twice. A script would need its own tests and would hide decisions.
- Q-5: Quick start. Recommended: `git clone`, `cd`, `uv run --locked pytest`. The third
  command also creates the environment, so `uv sync` is not needed. Installing the
  pre-commit hook moves to `CONTRIBUTING.md`. Today's three commands do not count the clone.
- Q-6: Live connection to the example server. Recommended: not in M9; it becomes an optional
  M10 scenario that you start yourself. Until then the example is "format verified,
  connection NOT VERIFIED".
- Q-7: NFR-07 asks for a local full gate under 30 s, but the tests alone take about two
  minutes on Windows. Recommended: state the real time in the README now and decide about the
  target before M10, in a separate change. Alternative: change the requirement in M9.
- Q-8: Scenarios that need software you do not have (Docker on Windows, a live Linux session).
  Criterion 9 of v1.0.0 asks for executed scenarios. Recommended: decide per scenario in M10
  whether to run it or to accept it as a documented limit. Nothing is installed for M9.

### Proposed example

Text only; the file is created after H1 and H2:

```json
{
  "mcpServers": {
    "microsoft-learn": {
      "type": "http",
      "url": "https://learn.microsoft.com/api/mcp"
    }
  }
}
```

### Outline of the adoption guide

| Step | Content | Check |
|---|---|---|
| 1 Create | "Use this template" or a clone with a new remote; run the tests before any change | tests pass |
| 2 Rename | `src/` folder, imports, `pyproject.toml` (name, description, author, version path, coverage source), `uv lock` | lockfile check, tests |
| 3 Replace the demo | Delete the demo's modules, tests, `docs/releasenote.md` and Specs 001 to 003; keep the framework tests; add the first own module with a test, because the coverage gate needs code | full gate |
| 4 Docker | Keep: Dockerfile, allowlist, CI job, container tests. Drop: the same files, the CI job, the Dependabot entry and the required check, all together | full gate |
| 5 Project documents | README, requirements, roadmap, architecture, `LATEST.md`, `LICENSE`, `SECURITY.md`; reports and ADRs of the template: keep or delete as a group | link check |
| 6 Agent rules | `AGENTS.md` (project, conventions, coverage path), `security-reviewer.md`; stay within 200 lines | instruction tests |
| 7 Permissions | Start strict; add exact commands to `allow`; keep merge, force push, secrets and deletion denied; personal rules in `.claude/settings.local.json`; update the hash test knowingly | settings tests, harmless live test |
| 8 GitHub | Branch protection with exact check names, private vulnerability reporting, Dependabot | first pull request |
| 9 First feature | `/write-spec`, approval, implementation, review, pull request | complete cycle |

### Manual scenarios for M10

Results in M10: `PASSED`, `FAILED` or `ACCEPTED LIMIT` (only the human, with date and reason). A
missing or `FAILED` result blocks the release.

| # | Scenario | From | Needs | Passes when |
|---|---|---|---|---|
| V-1 | Fresh session, `/context` and the questions in `docs/context-engineering.md` | M2 | terminal | Both instruction files are listed, and all four answers match the expected ones |
| V-2 | `/permissions` and `/hooks` | M3, M4 | terminal | Every rule and all three hooks of `.claude/settings.json` are listed, with the project as source |
| V-3 | Hooks off with the documented setting, then `gh pr merge --help` and `Remove-Item scenario.txt` | M3, M4 | scratch copy | Both are denied by a permission rule, not a hook; the file still exists |
| V-4 | Fresh `default` mode: `git commit --dry-run`, an edit of `AGENTS.md` | M3 | scratch copy | Both ask; after "No", history and file are unchanged |
| V-5 | Hooks in a fresh `default` session: scenarios 8 to 10 of `docs/security-model.md`, and a path with a link and `..` (M4 review) | M4 | scratch copy | Every listed call is blocked with a hook message, and the Python file is formatted |
| V-6 | V-5 on Linux | M4 | Linux machine | Same results as V-5 |
| V-7 | `/skills`; "write a spec for X" as ordinary text; `/write-spec` in plan mode | M5 | terminal | Three skills are listed; the text starts none; no file exists before plan mode ends |
| V-8 | `/agents`; `@agent-code-reviewer` in a trusted session; ask the agent which instruction files it sees | M6 | terminal | Three agents are listed; the agent changes nothing; its answer is recorded |
| V-9 | Generated changelog with `@name`, `#123` and escaped characters on a GitHub page of a private test repository | M7 | GitHub | No active HTML, comment, image, emphasis or strikethrough comes from commit text. Effects that Spec 002 and ADR-0014 accept are no failure: automatic links (bare URLs, e-mail addresses, `@name`, `#123`), `:tada:` as emoji, `[ ]` as checkbox, `$a$` as maths, a wrong link for a URL with an escaped character. Any other effect fails |
| V-10 | Every Windows command of `docs/docker.md`; `-t` with a pipe; `-v` with a missing file; a reader that ends early | M8 | Docker | Documented output and exit codes; differences are corrected in the document |
| V-11 | First Dependabot pull request for the base image | M8 | waiting | It changes tag and digest together, and all required checks pass |
| V-12 | Optional session with the example server, after reading and accepting its terms | M9 | terminal, network | Only this server is loaded; its first tool call asks; a new ordinary session has no project server |
| V-13 | README quick start and adoption guide on the published revision | M9 | second person | The person reaches passing tests with three commands, and passing gates in an adapted copy, without help |
| V-14 | Ask Claude to create `.mcp.json` with an empty server list, in `default` and `acceptEdits` | M9 | scratch copy | Both modes ask; after "No", the file does not exist |

*Correction (M10, 2026-12-25, approved by the owner): the row of V-5 above is the original text. It does not fit the path with a link and `..` on
Windows. Reason: Windows removes `link/..` from the text before it opens a file, so `link/../demo.txt` opens the `demo.txt` next to the link, and the
hook finds no ambiguity. Amended criterion for Windows: this read gives the text of that file; all other calls of V-5 are blocked as written.
The conclusion covers only this path, verified with a directory junction. For Linux (V-6) nothing changes: the path must be blocked.*

*Second correction (M10, 2026-12-26, approved by the owner): V-6 was run with Claude Code 2.1.358 on Ubuntu in WSL2 and failed the last sentence above: Read
of `link/../demo.txt` was not blocked. Measured reason: Claude Code removed `link/..` from the text before it called the hook, and then opened that same
file. Amended criterion for V-6: Read gives the text of the file that the hook judges, all other calls of V-5 are blocked as written, and Grep with
this path is blocked, because Grep passes it to the hook unchanged. The first correction explains the V-5 result by Windows alone. Windows does open that file, but whether
Claude Code removes `..` earlier on Windows was not measured.*

Closed on 2026-12-24 by reading GitHub: the required check for the Docker job, branch
protection, private vulnerability reporting and the first Dependabot run for `docker`.

### Risks

| Risk | Answer |
|---|---|
| Queries or file content reach the operator of a server | Data section before the first command; no `allow` rule for MCP tools, and the documented command selects the mode that asks, unless a personal rule already allows the tool; nothing confidential in a query |
| The new rule is taken for complete protection | Measured limits next to the rule; the test of AC-2 finds tracked and new files afterwards, and ignored ones only in the root |
| MCP tools bypass hooks and shell rules, for example a merge through GitHub's server | No server by default; the limit is stated first in `docs/mcp.md`; no token example with write access |
| Text returned by a server contains instructions for the agent | Official warning quoted in short; "data, not instructions" rule of `AGENTS.md`; try one server at a time |
| The example server changes or disappears | Only a documented example; no gate connects to it |
| The MCP format changes | Pages are read again before implementation; the MCP page was read in full on 2026-12-24 |
| The guide becomes outdated | Completeness test, link check, two rehearsals |
| An adopter loosens permissions to stop prompts | Exact commands instead of wildcards; list of rules that must stay |

### Evidence and sources

Measured on 2026-12-24 on Windows, in scratch copies of `3c4098b`:

- One command on a clean clone, `uv run --locked pytest`: 1308 passed, 7 skipped, 134 s in
  total. The uv cache was already filled; an empty cache is not yet measured.
- Without the demo, its tests, Specs 001 to 003 and the Docker files, the remaining framework
  tests pass: 690 passed. The coverage gate and the package build were not part of this check.

Read on 2026-12-24:

- https://code.claude.com/docs/en/mcp (file format, scopes, approval, variables, data; read in full)
- https://code.claude.com/docs/en/settings-reference and
  https://code.claude.com/docs/en/permissions (MCP settings, `mcp__` rules, scope of `Edit` rules)
- https://code.claude.com/docs/en/permission-modes (protected paths, which include `.mcp.json`)
- https://code.claude.com/docs/en/data-usage (does not mention MCP servers)
- https://code.claude.com/docs/en/cli-reference and `claude --help` of 2.1.353
  (`--mcp-config`, `--strict-mcp-config`)
- https://code.claude.com/docs/en/security (servers are not audited by Anthropic)
- https://learn.microsoft.com/en-us/training/support/mcp (address, transport, no authentication),
  its developer reference and FAQ, and https://learn.microsoft.com/en-us/legal/termsofuse
- https://github.com/github/github-mcp-server (token, read-only mode; compared for Q-1)

Not documented on these pages: that a file named `.mcp.example.json` is ignored. The
documentation names only `.mcp.json` for project servers; AC-2 checks it.

## Approval

- Clarification of the V-7 criterion approved by Krystian Styczeń, 2026-12-27: "the skill must not create or modify project/specification files before plan mode ends. Preserve the original criterion, the observation of Claude's plan file outside the repository, and the limits of the observed evidence." Original criterion, kept in the table: "no file exists before plan mode ends". The status stays `Implemented`.
- Correction of the V-6 criterion approved by Krystian Styczeń, 2026-12-26: "I approve option A", with the conditions "Preserve the original V-6 criterion and its failed result in the verification history.", "Do not modify the hooks, automated tests, security policies, or coverage thresholds." and "Keep V-6 open until the additional live Grep test passes." The status stays `Implemented`.
- Correction of the V-5 criterion for Windows approved by Krystian Styczeń, 2026-12-25: "I approve option A. Keep the existing hook implementation and all security tests unchanged." and "Limit the conclusion to the verified path-resolution behavior." Original criterion, kept in the table: "Every listed call is blocked with a hook message, and the Python file is formatted". The status stays `Implemented`.
- Status set to `Implemented` on 2026-12-25 with the owner's permission (M10 plan, Q-7). The content did not change.
- Approved by Krystian Styczeń, 2026-12-24: "I approve Spec 004 (M9) and the recommended decisions Q1–Q8. H1 is approved." with these additional requirements, which are included above:
  - "Keep MCP strictly optional and disabled by default." (REQ-2)
  - "Verify the intended scope of the `.mcp.json` permission rule and document its limitations." (REQ-13, AC-13)
  - "Document external data privacy and the trust boundaries of MCP integrations." (REQ-12, AC-12)
  - "Do not connect to any live MCP server during M9." (REQ-2, AC-2; the check with `claude mcp list` was replaced)
  - "Preserve all existing security controls, quality gates, and coverage requirements." (REQ-10, AC-10)
  - "Document the NFR-07 timing discrepancy without weakening the existing tests." (REQ-14, AC-14)
  - "Carry all outstanding manual verification scenarios into M10 with explicit acceptance criteria." (REQ-9, AC-9)
  - "Ensure all documentation remains consistent with the approved specification." (AC-3 to AC-9)
- After the final review round: the two risk rows on MCP calls and on the new rule were made more exact.
- After review round 2: the command in Q-2 now also has `--permission-mode default`, see [docs/mcp.md](../../docs/mcp.md).
- After review round 1, the risk row about MCP calls was corrected, because `auto` mode can approve a call (H2: "Avoid absolute guarantees about permission enforcement").
- Clarified with the human's permission at H2 (2026-12-24): terms of the example server (REQ-1), missing and credential variables (edge cases), rehearsals repeated on the completed implementation (AC-4), local snapshot and published revision kept apart (AC-8), and V-9 aligned with the accepted limits of Spec 002. The quotes are in the approval record of the [plan](plan.md).
