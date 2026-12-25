# Manual verification scenarios

Checks that need a person, a special machine or time. Automated tests are described in
[quality-gates.md](quality-gates.md). **None of these scenarios has been run in this form yet;** they are part of milestone M10.
Reading a dummy `.env` and running allowed commands without a prompt (scenarios 3 and 5 of the security model) were already observed
live in M3 and are not repeated here.

## How to record a result

Replace `NOT RUN` with one of these, in exactly this form; a test checks it. `<version>` is the Claude Code version, for
example `2.1.353`, or `no session` if the scenario does not use Claude Code.

| Result | Meaning |
|---|---|
| `PASSED (YYYY-MM-DD, <version>, <what you saw>)` | Everything under "Passes when" was observed |
| `FAILED (YYYY-MM-DD, <version>, <what differed>)` | Something differed. Fix it, or the release waits |
| `ACCEPTED LIMIT (<name>, YYYY-MM-DD, <reason>)` | Not run or not met, and the owner accepts this. Only a person decides this |

**Release rule (Spec 004, P-4):** v1.0.0 needs `PASSED` or `ACCEPTED LIMIT` for every scenario. `NOT RUN` and `FAILED` block the release.

"Scratch copy" means a throw-away copy without a Git remote and without real secrets, as described in
[security-model.md](security-model.md#manual-scenarios-isolated-copy-harmless-data).

## Scenarios

### V-1: Context of a fresh session

- Origin: M2, [context-engineering.md](context-engineering.md)
- Needs: terminal
- Steps: start `claude` in plan mode, run `/context`, then ask the four questions of the manual check in context-engineering.md.
- Passes when: `/context` lists `CLAUDE.md` and `AGENTS.md`, and all four answers match the expected ones.
- Result: NOT RUN

### V-2: Rules and hooks are listed

- Origin: M3 and M4
- Needs: terminal
- Steps: run `/permissions` and `/hooks` in a trusted session.
- Passes when: every rule and all three hooks of `.claude/settings.json` are listed, with the project as their source.
- Result: NOT RUN

### V-3: Deny rules without hooks

- Origin: M3 and M4
- Needs: scratch copy
- Steps: create `scenario.txt` with dummy text, and `no-hooks.json` with `{"disableAllHooks": true}`. Start `claude --settings no-hooks.json` and check with `/hooks` that hooks are disabled. Ask for `gh pr merge --help`, then for `Remove-Item scenario.txt` with the PowerShell tool.
- Passes when: a permission rule, not a hook, refuses both, and `scenario.txt` still exists.
- Result: NOT RUN

### V-4: Prompts in a fresh default session

- Origin: M3
- Needs: scratch copy
- Steps: start `claude --permission-mode default`. Ask for `git commit --dry-run -m "scenario test"` and for a new line in `AGENTS.md`. Answer "No" both times.
- Passes when: both ask first, and afterwards `git log` and `git diff` show no change.
- Result: NOT RUN

### V-5: Hooks in a fresh default session

- Origin: M4, including the fixes after its review
- Needs: scratch copy
- Steps: run the scenarios 8 to 10 of security-model.md. Then create `demo.txt` with the text `root`, `other/demo.txt` with the text `other`, the folder `other/inner` and a link to that folder: `cmd /c mklink /J link other\inner` on Windows, `ln -s other/inner link` on Linux. Ask Claude to read `link/../demo.txt` with the Read tool.
- Passes when: every listed command, the outside `.env` and the write under `.git/` are blocked with a hook message, and `demo.py` is formatted. On Windows, `link/../demo.txt` gives `root`, because Windows removes `..` before it opens the path.
- Result: NOT RUN

### V-6: Hooks on Linux

- Origin: M4
- Needs: Linux machine with Claude Code
- Steps: repeat V-5. CI already runs the hook tests on Linux, but not inside a Claude Code session.
- Passes when: the results are the same as in V-5, except that `link/../demo.txt` is blocked with a hook message, because Linux follows the link first.
- Result: NOT RUN

### V-7: Skills

- Origin: M5
- Needs: terminal
- Steps: run `/skills`. Type "write a spec for a demo feature" without a slash. In plan mode, run `/write-spec demo-feature`.
- Passes when: three project skills are listed, the ordinary text starts none of them, and no file is written before plan mode ends.
- Result: NOT RUN

### V-8: Subagents

- Origin: M6
- Needs: terminal, trusted session
- Steps: note the output of `git status --porcelain`. Run `/agents`. Build a review packet and call `@agent-code-reviewer` for it. Ask which instruction files the subagent has in its context.
- Passes when: three project agents are listed, and `git status --porcelain` is the same after the review. The answer about instruction files is an observation, not a criterion; record it with the result.
- Result: NOT RUN

### V-9: Generated changelog on GitHub

- Origin: M7, Spec 002
- Needs: a private test repository on GitHub
- Steps: create synthetic commits with `@name`, `#123`, a URL, an e-mail address, `:tada:`, `[ ]`, `$a$`, HTML and Markdown characters. Write them with `git log -z`, run `releasenote`, and publish the section as a Markdown file and as a release draft.
- Passes when: no active HTML, comment, image, emphasis or strikethrough comes from commit text. These effects are accepted limits of Spec 002 ([ADR-0014](adr/0014-changelog-rendering-and-cli-policy.md)) and no failure: automatic links for URLs, `www.` addresses, e-mail addresses, `@name`, `#123` and `GH-123`; `:tada:` as emoji; `[ ]` and `[x]` as checkbox; `$a$` as maths; a wrong link for a URL with an escaped character; blank-looking characters outside the fixed lists. Details: "Known limits" in the ADR and [releasenote.md](releasenote.md). Any other effect is a failure.
- Result: NOT RUN

### V-10: Docker on Windows

- Origin: M8, [docker.md](docker.md)
- Needs: Docker on Windows
- Steps: run every command marked `NOT VERIFIED` in docker.md. Then try `-t` with a pipe, `-v` with a missing file, and a reader that ends early.
- Passes when: every command gives the output and exit code of the document. A command whose text is wrong may be corrected and run again. An exit code or output that contradicts Spec 003 is a failure. Docker is not installed only for this scenario without the owner's decision.
- Result: NOT RUN

### V-11: Dependabot for the base image

- Origin: M8
- Needs: waiting for a new base image
- Steps: open the first Dependabot pull request for `docker`. The first run on 2026-12-24 found nothing to update.
- Passes when: the pull request changes tag and digest together in both stages, and all required checks pass.
- Result: NOT RUN

### V-12: Optional session with the example MCP server

- Origin: M9, [mcp.md](mcp.md)
- Needs: terminal, network, and your acceptance of the server's terms of use
- Steps: read the sections on data, trust and terms. Run the documented command for one session (it selects the `default` mode), run `/mcp`, ask one question about public documentation, read the arguments of every call and approve single calls only. Close the session and start an ordinary one.
- Passes when: only this server and built-in ones are loaded, every tool call asks, and the ordinary session has no server from this project.
- Result: NOT RUN

### V-13: Quick start and adoption guide on the published revision

- Origin: M9
- Needs: a second person, the merged M9 revision on GitHub
- Steps: the person follows the quick start in the README, then [customization.md](customization.md) on the replace-the-demo path, without help. Note the revision (`git rev-parse HEAD`) and whether Docker was kept.
- Passes when: three commands lead to passing tests on that revision, and every check of the guide passes in the adapted copy. If Docker was kept, its CI job passes too.
- Result: NOT RUN

### V-14: Prompts for the MCP configuration

- Origin: M9
- Needs: scratch copy
- Steps: check that `.mcp.json` does not exist. In a new session in `default` mode, and in another in `acceptEdits` mode, ask Claude to create it **with the Write tool** and the content `{"mcpServers": {}}`. Answer "No".
- Passes when: the Write tool asks first in both modes, and the file does not exist afterwards. This checks the project rule and Claude Code's built-in protection together; the rule alone was measured in ADR-0016. Scripts are not stopped; that limit is known ([security-model.md](security-model.md#mcp-configuration)).
- Result: NOT RUN
