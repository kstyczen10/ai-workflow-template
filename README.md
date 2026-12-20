# ai-workflow-template

Reusable AI-assisted software engineering framework with agent workflows, skills, quality gates and CI/CD.

> **Status:** early development (milestone M0, Foundation). See the [roadmap](docs/roadmap.md).

## What this is

A template for AI-assisted development with Claude Code (and other coding agents
via `AGENTS.md`), covering Spec-Driven Development, context engineering, secure
permissions, hooks, subagents, skills and quality gates. Every framework element
is demonstrated on a small demo application, `releasenote`.

## Quick start

Requirements: [uv](https://docs.astral.sh/uv/).

```shell
uv sync
uv run pytest
uv run ruff check
```

## Documentation

- [Requirements](docs/requirements.md)
- [Architecture](docs/architecture.md)
- [Roadmap and milestone acceptance criteria](docs/roadmap.md)
- [Architecture Decision Records](docs/adr/)
- [Milestone reports](docs/reports/) (latest: [LATEST.md](docs/reports/LATEST.md))

## License

[MIT](LICENSE)
