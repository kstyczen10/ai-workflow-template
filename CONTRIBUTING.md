# Contributing

Thank you for your interest. `ai-workflow-template` is maintained on a best-effort basis. For anything larger than a small fix,
open an issue first, so that nobody works on something that cannot be merged.

**Security problems:** do not open an issue. Follow [SECURITY.md](SECURITY.md).

## Set up

You need Git and [uv](https://docs.astral.sh/uv/) 0.12.16 or later. uv gets the right Python version if it is missing.

```shell
uv sync --locked
uv run --locked pre-commit install
```

The second command installs the Git hook, once per clone. Its first run downloads its tools and can take a few minutes. Docker is needed
only for the container tests, which also run in CI. Claude Code is optional.

## Make a change

1. Create a branch from `main`: `feat/`, `fix/`, `docs/`, `chore/` or `ci/` plus a short name. Do not commit to `main`: the pre-commit hook
   refuses it once it is installed, and branch protection refuses the push.
2. Decide what the change needs:

   | Change | Needed first |
   |---|---|
   | Typo, small fix | nothing |
   | New feature or changed behaviour | an approved spec, see [docs/workflow.md](docs/workflow.md) |
   | Decision that is hard to reverse, or that changes an earlier one | an ADR, see [docs/adr/TEMPLATE.md](docs/adr/TEMPLATE.md) |
   | Dependencies, CI, quality gates, permissions, hooks, agents | agreement in an issue; a pull request of its own |

3. Follow the conventions in [AGENTS.md](AGENTS.md). They apply to people and agents.
4. Write tests that check behaviour. Never weaken a test, threshold or check to make a change pass.
5. Run every command of the table "Commands" in [AGENTS.md](AGENTS.md). Details and known limits:
   [docs/quality-gates.md](docs/quality-gates.md).
6. Commit with [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/), in English: `fix: handle empty input`.

## AI-assisted changes

AI assistance is welcome and must be visible:

- Say in the pull request which tool you used. The template has a field for it.
- **You are responsible.** Read and understand every line before you submit it, and tick "a human reviewed every change" only if that is
  true.
- Report only checks that really ran. Mark everything else as not verified.
- Never paste credentials, personal data or private code into a tool.
- Agents must not merge, and must ask before every commit and push. The permission rules support this but cannot enforce it in every case. Reviews by the subagents are advice, not approval.
- Keep the permission rules and hooks active, see [docs/security-model.md](docs/security-model.md). No MCP server is configured; read
  [docs/mcp.md](docs/mcp.md) before you use one.

## Open a pull request

- Fill in the template completely. One topic per pull request.
- All required checks must pass. They need no secrets, so they also run for forks; the maintainer may have to start them for a first
  contribution.
- A person reviews and merges (squash merge). Expect questions about tests and about claims that are not verified.

By contributing, you agree that your contribution is licensed under the [MIT License](LICENSE).

## Use the template for your own project

That needs no contribution here. See [docs/customization.md](docs/customization.md).
