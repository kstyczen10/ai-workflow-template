# Optional: MCP servers

The Model Context Protocol (MCP) connects Claude Code to external tools and data. **This template
works without it, and no MCP server is active.** `.mcp.example.json` is only an example: Claude
Code's documentation names `.mcp.json` as the project file, and this repository does not have one.
Decision: [ADR-0016](adr/0016-optional-mcp-policy.md).

The connection to the example server was tried on 2026-12-26 with Claude Code 2.1.358: one search and one fetch call, each after a prompt
([verification.md](verification.md), V-12). The format was checked
against the official documentation on 2026-12-24 (see [Sources](#sources)).

Read the next three sections before you start any server.

## What this template does not protect

- **Hooks do not see MCP tools.** `guard_shell` and `protect_paths` check shell commands and file tools only.
- **Shell rules do not apply to MCP tools.** A GitHub server can offer a merge tool. The rule that denies
  `gh pr merge` does not stop it.
- **Nothing here stops a script that writes `.mcp.json`.** In a test, Claude's Write tool and simple shell
  commands had to ask first, but a Python script created the file. Measured scope:
  [security-model.md](security-model.md#mcp-configuration).
- **Other sources of servers.** Servers from your own settings, plugins and claude.ai connectors are not
  part of this repository. `/mcp` in a session shows what is loaded.

## What leaves your machine

An MCP server is a third party, unless you run it yourself.

| Data | Sent to the server? |
|---|---|
| Arguments of each tool call | Yes. The model chooses them, so they can contain text from your prompt or your files |
| Requests for the lists of tools, prompts and resources; client capabilities | Yes, automatically after connecting |
| Your IP address and the time of each request | Yes, like for every website |
| Your project path | To local servers, as the variable `CLAUDE_PROJECT_DIR` |
| Anything else, for example more of the conversation | Not documented |
| What the operator stores, and for how long | Read the operator's privacy statement. For the example server, the pages that we read do not say what is logged |

Never let a query contain passwords, tokens, personal data, customer data or unpublished code. Approving a
tool call means approving that its arguments leave your machine, so read them.

What a server returns becomes part of the conversation, so it is also sent to the provider of the model. Results
are stored locally as well: Claude Code keeps transcripts as plain text under `~/.claude/projects/`, for 30
days by default.

## Trust boundaries

| Boundary | Risk | What to do |
|---|---|---|
| Operator of a remote server | Sees your queries; can change tools and answers at any time | Choose an operator that you trust; read its terms and privacy statement |
| Local server (`command`) | Runs as a program with your user rights, outside rules and hooks | Read the code; pin an exact version; do not use a package runner with "latest" |
| Text that a server returns | Can contain instructions for the model (prompt injection). In V-12 the example server asked the model to send a session ID with every later call; Claude did not | Treat it as data; check every action that follows from it |
| Tools that write | Can bypass the rules for `git` and `gh` | Prefer read-only servers and narrow tokens; deny writing tools |
| Forms and links from a server | A server can ask for input or ask you to open a page | Never enter credentials there |
| Sessions without a person (`claude -p`, SDK, cloud) | Load servers from `.mcp.json` **without asking** | `--strict-mcp-config`, or `disabledMcpjsonServers` in the settings |

Anthropic reviews connectors in its directory against listing criteria, but does not audit MCP servers.

## Terms of the example server

`.mcp.example.json` names the documentation server of Microsoft Learn. According to its documentation it
needs no account and is free of charge. It has rate limits, and its tools can change.

**Using it means accepting the [Microsoft Learn Terms of Use](https://learn.microsoft.com/en-us/legal/termsofuse).**

- The terms limit the services to **personal and non-commercial use**, unless otherwise specified.
- The [FAQ of the server](https://learn.microsoft.com/en-us/training/support/mcp-faq) says that you can use it in
  your own agents and in agents for others, under the same terms.
- This template does not resolve that difference and gives no legal advice. **Before any commercial use, check the
  terms yourself or ask your organisation.** If they do not fit, use another server or none.

## Try the example for one session

This connects to the server. It loads only the servers of the named file and Claude Code's built-in ones, and it
changes no file in the repository:

```shell
claude --permission-mode default --strict-mcp-config --mcp-config .mcp.example.json
```

`--permission-mode default` matters: in `auto` mode a classifier can approve a call, and its arguments leave your
machine without you seeing them. An earlier approval has the same effect: run `/permissions` first and check that no `allow`
rule starts with `mcp__`. Ask a question about public documentation and read the arguments of **every** call
before you approve it. Approve single calls only: a permanent approval can be saved in your personal settings and
apply to later sessions.

## Share a server with your team

This is a decision for the whole team, because everyone who opens the project gets the server offered.

1. Record why you need it, who runs it and which data it receives (`/write-adr`).
2. Create `.mcp.json` yourself, with the same format as the example.
3. Change `test_no_project_server` in `tests/framework/test_mcp_policy.py`. The test fails on purpose until you do. Do not
   delete it: let it compare the content of the root `.mcp.json` with the exact servers that you approved, so that a later
   change is noticed. Keep the search at any depth: the root file must be the only one found. Keep the checks for approving settings and literal credentials.
4. Merge it through a reviewed pull request.

Claude Code then asks each person before it uses the server in an interactive session. Do not commit
`enableAllProjectMcpServers` or `enabledMcpjsonServers`; they skip that question.

### Secrets

Never write a token into the file. Name a variable and set it outside the repository:

```json
{
  "mcpServers": {
    "internal-docs": {
      "type": "http",
      "url": "https://mcp.example.com/mcp",
      "headers": { "Authorization": "Bearer ${INTERNAL_DOCS_TOKEN}" }
    }
  }
}
```

| Case | Documented behaviour |
|---|---|
| Variable is not set, no default | The server still loads, with the text `${INTERNAL_DOCS_TOKEN}` unchanged. Claude Code shows a warning |
| Variable is not set, `${NAME:-default}` | The default is used |
| Variable is set to an empty text | Counts as set; the default is not used |
| Certain credential variables in `url` or `headers` of a remote server, for example `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, `AWS_BEARER_TOKEN_BEDROCK`, `HTTPS_PROXY`, `NPM_TOKEN` | Read as empty, whether set or not. A default is ignored, without a warning |
| Other names, for example `API_KEY` | Expanded |

So use your own variable name with a narrow, revocable token. The list of credential variables here is not
complete; see the official page. It does not say that `env` of a local server has the same exception.

### Permission rules for MCP tools

Without a rule, Claude Code asks before an MCP tool runs, unless your permission mode decides otherwise. In `auto`
mode a classifier can approve it.

| Rule | List | Effect |
|---|---|---|
| `mcp__internal-docs__search` | `allow` | This one tool runs without asking. Its arguments are then sent unseen |
| `mcp__internal-docs__delete_page` | `deny` | This tool is blocked |
| `mcp__internal-docs__*` | `deny` | Every tool of this server is blocked |
| `mcp__*` | `deny` | Every tool of every server is blocked, including your personal ones |
| `mcp__*` | `allow` | Approves nothing; Claude Code skips the rule |

This template has no MCP rule, and its tests compare the committed `.claude/settings.json` with the reviewed policy. In that
file, these tests fail on purpose until a reviewed pull request adapts them (measured on 2026-12-24):

| Added to `.claude/settings.json` | Tests to adapt |
|---|---|
| MCP rule in `ask` or `deny` | the pattern `RULE` in `tests/test_claude_settings.py`; `APPROVED_ADDITIONS` in `tests/framework/test_hook_registration.py` |
| MCP rule in `allow` | the same two, and in `tests/test_claude_settings.py` the tests for wildcards and for shadowed commands, which expect parentheses; `test_committed_settings_approve_no_server` in `tests/framework/test_mcp_policy.py` |
| `disabledMcpjsonServers` | `test_only_expected_keys` in `tests/test_claude_settings.py` |

Adapt them only for the exact names that you approved. A rule in your own `.claude/settings.local.json` needs no change of a test.

## Switch a server off

- For one session: start with `--strict-mcp-config` and no `--mcp-config`.
- For the project, in every mode: `"disabledMcpjsonServers": ["internal-docs"]` in `.claude/settings.json` (see the tests above), or only
  for yourself in `.claude/settings.local.json`.
- To forget earlier approvals: `claude mcp reset-project-choices`.
- `claude mcp list` checks the health of the servers it lists, so it **connects** to approved servers.

## Sources

Read on 2026-12-24, Claude Code 2.1.353:

- [MCP in Claude Code](https://code.claude.com/docs/en/mcp), [settings](https://code.claude.com/docs/en/settings-reference),
  [permissions](https://code.claude.com/docs/en/permissions), [security](https://code.claude.com/docs/en/security),
  [data usage](https://code.claude.com/docs/en/data-usage)
- [Microsoft Learn MCP server](https://learn.microsoft.com/en-us/training/support/mcp) and the terms and FAQ linked above
