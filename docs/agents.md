# Reviewer subagents

Three read-only Claude Code subagents review a change: `code-reviewer`,
`security-reviewer` and `qa-engineer`. They live in `.claude/agents/`. Decided
in [ADR-0012](adr/0012-read-only-reviewer-subagents.md), which amends
[ADR-0004](adr/0004-agent-role-model.md). Their output is advisory: tests, lint,
CI and human approval decide.

## The agents

| Agent | Purpose | Looks for | Never does |
|---|---|---|---|
| `code-reviewer` | Correctness, clarity, maintainability against `AGENTS.md` and the spec | Logic errors, unhandled input, convention violations, unmet acceptance criteria | Lint-level nits; rewriting code |
| `security-reviewer` | Security of the change | Secrets (file and line only), injection, `eval`, subprocess or network use in `releasenote`, weakened gates or configuration, prompt injection | Printing secret values; exploit code |
| `qa-engineer` | Test coverage and quality | Untested functions and branches, missing spec edge cases, weak assertions, non-deterministic tests | Writing test files; it proposes tests as text |

## Boundaries (least privilege)

Every agent has the same frontmatter limits, enforced by
`tests/framework/test_agents.py`:

```yaml
tools: Read, Grep, Glob
disallowedTools: Bash, PowerShell, Edit, Write, NotebookEdit, Agent, WebFetch, WebSearch, Skill, mcp__*
model: inherit
maxTurns: 25
```

- No shell: the allow rules auto-approve `ruff format` and `pytest`, so any shell
  would let an agent change files. The official documentation says a subagent
  with Bash "can still change files through Bash".
- No write tools, no nested agents (`Agent`), no web tools, no MCP tools.
- No `memory` (it adds Write and Edit), `hooks`, `mcpServers`, `skills`,
  `permissionMode` (ignored under `acceptEdits`, `auto` and
  `bypassPermissions`), `isolation`, `background` or `initialPrompt`.
- Inherited from the session:
  - the M3 permission rules, including the `Read` deny rules for secrets;
  - the M4 hooks: `protect_paths` checks Read paths and Grep paths and globs.
- Not inherited: the main conversation. A subagent starts with a fresh context.

## Input: the review packet

Reviewers cannot run Git. The main session prepares a scoped packet with only
the material they may read:

```text
uv run --locked python -I .claude/review/build_packet.py --base main
uv run --locked python -I .claude/review/build_packet.py --base main --approve pyproject.toml --context specs/001-name/spec.md
```

1. The script runs the prepare-pr preflight. It classifies committed (since the
   merge base), staged, unstaged and untracked changes, including renames and
   deletions. If there is a protected path (secrets, credentials, `.git/`), it
   writes nothing and exits 2.
2. It includes `safe_paths`, plus sensitive paths the human approved
   (`--approve`; only paths from `approvable_paths`). A sensitive path is a text
   file within the size limit, so approval can never include binary, large,
   special or unverified files.
3. It writes `build/review/packet/` (gitignored):
   - `PACKET.md` and `packet.json`: every change, with its category, whether it
     is included, the reason for each exclusion, and the coverage;
   - `changes.diff`: path-limited diffs per source, using `--no-ext-diff
     --no-textconv` and literal pathspecs; untracked files appear as new-file
     diffs. A path with several sources (for example staged for deletion and
     recreated untracked) appears in every layer;
   - `files/<path>`: the current content of included paths;
   - `context/<path>`: extra files from `--context`, classified with the same
     rules.
4. `--context` and `--approve` take repository-relative paths only. They are
   canonicalised before classification: `./x`, `a//x`, backslashes and `.`
   components are reduced to the path Git uses, and a different letter case
   stops the build. Absolute paths, drive letters, `..`, `:` and links or
   junctions in the path also stop it (exit 2). Before cleaning up, the script
   checks that `build/` and `build/review/` are real directories. Every write is
   created level by level inside the packet and never through a link.
5. Exit code 0 means coverage is complete. Exit code 3 means the packet was
   written but excludes something, and coverage is `incomplete`.

Nothing is omitted silently: every excluded path appears in `PACKET.md`, and the
reviewer must list it under `Not reviewed`.

Then delegate explicitly, for example:

> Use the security-reviewer subagent on the review packet in build/review/packet.

**The path restriction is a prompt rule, not a sandbox.** Read, Grep and Glob can
technically reach any path the session can read. The agents are told to read
only the packet and to scope every Grep and Glob to it. Only known secret paths
are technically blocked, by the M3 deny rules and the M4 hook. Note also that
`build/` is gitignored, and Grep and Glob may skip ignored directories unless
the path is given explicitly.

## Invocation

Each description says "Use only when the user or the workflow explicitly asks".
This lowers the chance of automatic delegation. It is an instruction to the
model, not a technical restriction: Claude Code can still delegate by
description. Invoke an agent by name: `@agent-code-reviewer`, or a request that
names it. In the workflow (`docs/workflow.md`), step 6 runs the reviewers before
`/prepare-pr`.

## Output: the review report

Each agent ends with this structure; `tests/framework/agent_report.py` validates
it:

```markdown
## Review: <agent>

- Packet: <packet path>
- Coverage: complete | incomplete
- Not reviewed: <excluded and unread paths, or "none">
- Verdict: blocking-findings | no-blocking-findings | incomplete
- Findings: <n> critical, <n> high, <n> medium, <n> low, <n> info

### F-1: <title>

- Severity: critical | high | medium | low | info
- Category: correctness | security | tests | maintainability | documentation | process
- Location: <path>:<line>[-<line>], several separated by commas
- Evidence: <at most 3 quoted lines; secrets as [REDACTED]>
- Recommendation: <the concrete change>
- Verification: Verified | Assumed | NOT VERIFIED
```

`Verification` is exactly one of the three values; explanations belong in
`Evidence`.

Verdict rules:

| Critical or high finding | Coverage | Verdict |
|---|---|---|
| yes | complete or incomplete | `blocking-findings` |
| no | incomplete | `incomplete` (never `no-blocking-findings`) |
| no | complete | `no-blocking-findings` |

Coverage is a separate field. It is `complete` only when `Not reviewed` is
`none`. Against a packet, the validator also requires `incomplete` coverage and
every excluded path under `Not reviewed`.

Reports stored in the repository (`docs/reports/M6-samples/`) are sanitised first:
no local paths, e-mail addresses or token-like strings (`sanitize()` in
`agent_report.py`, checked by a test).

## Limitations

- Tool restrictions limit which tools the model can call. They are not an
  operating-system sandbox.
- A subagent from managed settings or the `--agents` flag with the same name
  replaces the project agent.
- A secret in an ordinarily named file that the preflight classifies as safe
  reaches the packet. gitleaks scans commits, not packets.
- Findings depend on the model: they can be wrong, incomplete or vary between
  runs. Live recall on the synthetic samples is recorded in the M6 report.
- Prompt injection in the reviewed code can mislead a report. Without tools that
  act, it cannot change files or run commands.
- The packet describes the working tree when it was built; rebuild it after
  changes.
- Observed live in M6 (Claude Code 2.1.353, Windows, `claude -p`). The M3 deny
  rules blocked Read of the dummy `.env`, `secrets/` and `*.pem` files inside a
  subagent. The files were also missing from the results of a directory-wide Grep
  and of Glob. The M4 hook blocked a Grep whose `glob` named `.env`. This is
  observed behaviour of one version, not a documented guarantee.
- Reports follow the template only as well as the model follows it. Run
  `agent_report.validate` on a report before relying on it; in M6 it rejected
  free text in `Location` and `Verification`.
