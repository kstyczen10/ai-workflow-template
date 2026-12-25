# ADR-0016: Optional MCP as an inactive example

- Status: Accepted
- Date: 2026-12-24
- Related: Spec 004, M9, FR-09, ADR-0005, ADR-0009, ADR-0010, ADR-0012

## Context

FR-09 asks for an optional MCP integration that is off by default. Facts that shape the decision
(official documentation read on 2026-12-24, Claude Code 2.1.353):

- Claude Code loads project servers from `.mcp.json`. Interactive sessions ask first;
  `claude -p`, SDK and cloud sessions load them without asking.
- The hooks of this template see only shell and file tools. A server's tool can therefore do what
  a shell rule forbids, for example merge a pull request.
- A server receives the arguments that the model chooses. What the operator stores is
  outside the control of this repository. Anthropic does not audit MCP servers.
- Text returned by a server enters the conversation and can contain instructions.
- `.mcp.json` is one of Claude Code's protected paths: `default` and `acceptEdits` ask, and in `auto`
  a classifier decides instead of the human.

The scope was measured twice in scratch folders on 2026-12-24, in `acceptEdits` mode and without any MCP
server. First with a stand-in name, so that only the `ask` rule could stop a write. Then with the final
settings, the real name and an empty server list, so that Claude Code's own protection worked too.

Each was one run on Windows. The commands were allowed in advance; other modes, systems and versions were
not measured.

| Way of writing the file | Rule alone (stand-in name) | Rule and built-in protection (`.mcp.json`) |
|---|---|---|
| Write tool, project root | stopped | stopped |
| Write tool, subdirectory | stopped | stopped |
| Write tool, other letter case (Windows) | stopped | stopped |
| Shell redirect `>` in an allowed command | **not stopped** | stopped, as a "sensitive file" |
| `tee` in an allowed command | **not stopped** | stopped |
| `cp` | **not stopped** | stopped, as a "sensitive file" |
| A Python script | **not stopped** | **not stopped** |

## Decision

1. **Example only.** The repository contains `.mcp.example.json` and never `.mcp.json`. No setting approves a
   server, no `allow` rule names an MCP tool, and no subagent or skill configures one. A test
   looks for the name in the tracked and new files of the working tree, at any depth. It finds the file
   afterwards; it does not block it.
2. **One server without credentials.** The example names the Microsoft Learn documentation server over
   HTTPS. It needs no account, token or local program. Its terms of use apply to whoever connects.
   They limit use to personal and non-commercial purposes "unless otherwise specified", while the
   server's FAQ allows use in one's own agents. The documentation shows this next to the example and
   leaves the decision to the reader.
3. **Deliberate start.** The documented way is one session with
   `--permission-mode default --strict-mcp-config --mcp-config`, so that calls ask unless a person's own settings already
   allow the tool. A
   shared `.mcp.json` is a team decision made in a pull request.
4. **One stricter rule.** `Edit(.mcp.json)` is added to `ask`. This extends ADR-0009; all other rules stay
   the same. In the measured cases it made Claude's file tools ask. By itself it did not stop shell
   commands, and nothing stopped a script. The rule is one layer that lowers the chance of an unnoticed change, not a guarantee.
5. **Trust and data first.** `docs/mcp.md` explains data flow and trust boundaries before the first command.
   Nothing confidential goes into a query, and returned text is data, not instructions.
6. **No connection in development or CI.** No gate or test contacts an MCP server.

## Alternatives considered

- **An active `.mcp.json`**: non-interactive sessions would connect without asking.
- **GitHub's MCP server as the example**: needs a token, and its write tools bypass the merge rule and the hooks.
- **A placeholder address**: safe, but the example could never be tried. It remains the fallback if the
  terms of the chosen server are not acceptable.
- **A local server started with a package runner**: would download and run code with the user's rights, against
  the pinning policy of ADR-0007.
- **`deny` for `mcp__*`**: would also block servers that a person configured for themselves, and tools of the
  host application (already rejected in ADR-0009).
- **`deny` for `.mcp.json`, or a new check in the shell hook**: a team that wants MCP would have to weaken a
  control first. The hook change is also outside the scope of M9.

## Consequences

- A clone never contacts a server by itself. Servers from a person's own settings, plugins or claude.ai
  connectors are not affected and stay their responsibility.
- Teams that adopt MCP must change the test on purpose, which makes the decision visible in review.
- The connection to the example server stays NOT VERIFIED until the optional M10 scenario V-12.
- The MCP format and the example server can change; the documentation records the date of the check.
- Accepted by Krystian Styczeń on 2026-12-24 at H2, with the clarification to avoid absolute guarantees and to
  document the verified scope.
