# ADR-0012: Read-only reviewer subagents

- Status: Accepted
- Date: 2026-12-21
- Related: M6, FR-03, amends [ADR-0004](0004-agent-role-model.md)

## Context

ADR-0004 defines three subagents: `code-reviewer`, `security-reviewer` and
`qa-engineer`. The last one was to write tests "by convention". The official
documentation (https://code.claude.com/docs/en/sub-agents) states:

- a subagent with Bash "can still change files through Bash";
- `memory` adds Read, Write and Edit;
- `permissionMode` in frontmatter is ignored when the session runs in
  `acceptEdits`, `auto` or `bypassPermissions`.

In this repository the allow rules auto-approve `ruff format` (rewrites files) and
`pytest` (runs repository code). Any agent with a shell could therefore change
files without a prompt.

## Decision

- All three agents are read-only reviewers with `tools: Read, Grep, Glob`.
  `disallowedTools` also lists Bash, PowerShell, Edit, Write, NotebookEdit, Agent,
  WebFetch, WebSearch, Skill and `mcp__*`, so a later widening of `tools` keeps the
  writers removed. No `memory`, `hooks`, `mcpServers`, `skills`, `permissionMode`,
  `isolation`, `background` or `initialPrompt`. `model: inherit`, `maxTurns: 25`.
- `qa-engineer` no longer writes tests. It proposes test cases as text; the main
  session decides and writes them. This amends ADR-0004.
- Reviewers see a change only through a review packet built by the main session
  with `.claude/review/build_packet.py`:
  - it reuses the prepare-pr preflight and covers committed, staged, unstaged and
    untracked changes, renames and deletions;
  - it includes only safe paths and sensitive paths the human approved;
  - it lists every excluded path with its reason and marks coverage
    `incomplete`;
  - a protected path stops the build.
- Reports follow a fixed Markdown structure with severity, category, location,
  evidence, recommendation and verification status. A coverage field is separate
  from the verdict:
  - `blocking-findings` for any critical or high finding;
  - otherwise `incomplete` when coverage is incomplete;
  - otherwise `no-blocking-findings`.
- Agents are invoked explicitly. The description says so; this is an instruction
  to the model, not a technical restriction.
- No changes to settings, hooks, skills or CI.

## Alternatives considered

- **Bash with a frontmatter PreToolUse hook allowing `git diff`/`log`/`show`**:
  frontmatter hooks of project agents are skipped in untrusted and `-p` sessions,
  and the allow rules include a formatter.
- **`qa-engineer` writes tests (ADR-0004)**: needs Edit/Write, which cannot be
  limited to `tests/` by tool restrictions.
- **Diff pasted into the prompt**: simpler, but it has no manifest of excluded
  paths and does not scale to large changes.
- **JSON reports**: easier to parse, harder to read in chat and in pull requests.

## Consequences

- The agents cannot change files, run commands, commit, push, merge or start
  other agents, as far as tool restrictions are enforced. This is not an OS
  sandbox.
- "Read only the packet" is a prompt rule: Read, Grep and Glob can technically
  reach other repository paths. Inherited M3 deny rules and the M4 hook block
  only known secret paths.
- The main session must build the packet before delegating; `docs/agents.md`
  documents the procedure.
- Review output stays advisory (ADR-0004). Deterministic gates and human approval
  decide.
