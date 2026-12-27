# ai-workflow-template

A template for AI-assisted development with Claude Code, in which people approve and tests decide.

[![CI](https://github.com/kstyczen10/ai-workflow-template/actions/workflows/ci.yml/badge.svg)](https://github.com/kstyczen10/ai-workflow-template/actions/workflows/ci.yml)

> **Status:** version 1.0.0, see the [changelog](CHANGELOG.md). Published versions are on the
> [releases page](https://github.com/kstyczen10/ai-workflow-template/releases); the current state of the work is in the
> [latest report](docs/reports/LATEST.md).

## What this is

Coding agents are fast, but they forget context, claim success too early and can run harmful commands. This repository shows one
way to work with that. Every part except the optional MCP example is demonstrated on a small Python application, `releasenote`, which turns Conventional Commits
into a version number and a changelog.

| Part | What it does | Read |
|---|---|---|
| Spec-driven workflow | spec, plan, tasks, implementation, review, with four approval points for a person | [workflow](docs/workflow.md) |
| Agent instructions | one short rule file for all agents; everything else is read on demand | [AGENTS.md](AGENTS.md), [context](docs/context-engineering.md) |
| Permission rules | routine commands run, risky ones ask, destructive ones are denied | [security model](docs/security-model.md) |
| Guard hooks | tested Python scripts that check shell commands and file paths | [security model](docs/security-model.md) |
| Reviewer subagents | three read-only reviewers for code, security and tests | [agents](docs/agents.md) |
| Skills | `/write-spec`, `/write-adr`, `/prepare-pr` | [workflow](docs/workflow.md) |
| Quality gates | tests with line and branch coverage on Windows and Linux; Ruff, secret scan and container tests on Linux | [quality gates](docs/quality-gates.md) |
| Decisions and reports | ADRs, and a report per milestone that separates verified from assumed | [ADRs](docs/adr/), [reports](docs/reports/) |
| MCP (optional) | an inactive example; nothing is connected | [MCP](docs/mcp.md) |

## Quick start

You need Git and [uv](https://docs.astral.sh/uv/) 0.12.16 or later.

```shell
git clone https://github.com/kstyczen10/ai-workflow-template.git
cd ai-workflow-template
uv run --locked pytest
```

The last command also creates the environment from the lockfile. The first run downloads the packages, and Python if needed. The tests
took about two minutes on one Windows laptop and three and a half on another one with 4 GB of memory. A few are skipped because they need Linux, Docker or the
right to create symbolic links. If you want to commit, continue with
[CONTRIBUTING.md](CONTRIBUTING.md).

## Use it for your own project

Follow [docs/customization.md](docs/customization.md). It covers renaming the package, replacing the demo, keeping or dropping Docker,
adjusting permissions safely and setting up GitHub.

## Work with Claude Code

1. Start `claude` in the repository and accept the workspace only after you have read `.claude/settings.json` and `.claude/hooks/`. Hooks are
   programs that run with your rights.
2. Begin in plan mode with a small feature: `/write-spec <name>`.
3. Approve the spec and the plan yourself. Agents have to ask before they commit or push, and merging is left to you. Permission rules back
   this up for the usual forms of these commands, not for every possible one.

Other agents can read `AGENTS.md`, but the permission rules, hooks, skills and subagents work only in Claude Code.

## Limits

- Rules and hooks reduce mistakes. **They are not a sandbox**; known gaps are listed in the [security model](docs/security-model.md#known-gaps).
- Some checks need a person: 12 of 14 [manual scenarios](docs/verification.md) passed, and 2 are accepted limits. A test
  of the adoption guide by an independent person is one of these two. Three passes (V-5, V-6, V-10) are against criteria that were
  amended with the owner's approval, and the criterion of V-7 was clarified after its run. **V-6 and V-10 failed their original criteria.**
  The criterion of V-5 was changed before its run, so no failure was recorded, but the run did not meet the original one either.
- Reviews by subagents vary between runs and never replace a human review.
- The template supports Python 3.12 and 3.13. Using it for another language was not tested.

## More documents

- Demo application: [usage](docs/releasenote.md), [in a container](docs/docker.md)
- Project: [requirements](docs/requirements.md), [architecture](docs/architecture.md), [roadmap](docs/roadmap.md), [specs](specs/README.md)
- Taking part: [contributing](CONTRIBUTING.md), [security policy](SECURITY.md)
- Releases: [changelog](CHANGELOG.md), [how a release is made](docs/releasing.md)

## License

[MIT](LICENSE)
