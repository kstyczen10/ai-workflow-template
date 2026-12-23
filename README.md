# ai-workflow-template

Reusable AI-assisted software engineering framework with agent workflows, skills, quality gates and CI/CD.

[![CI](https://github.com/kstyczen10/ai-workflow-template/actions/workflows/ci.yml/badge.svg)](https://github.com/kstyczen10/ai-workflow-template/actions/workflows/ci.yml)

> **Status:** early development (milestone M8, Docker). See the [roadmap](docs/roadmap.md).

## What this is

A template for AI-assisted development with Claude Code (and other coding agents
via `AGENTS.md`), covering Spec-Driven Development, context engineering, secure
permissions, hooks, subagents, skills and quality gates. Every framework element
is demonstrated on a small demo application, `releasenote`.

## Quick start

Requirements: [uv](https://docs.astral.sh/uv/).

```shell
uv sync --locked
uv run --locked pytest
uv run --locked pre-commit install
```

`--locked` fails instead of silently changing `uv.lock`. All checks are listed in
[docs/quality-gates.md](docs/quality-gates.md).

## Documentation

- [Using the demo application `releasenote`](docs/releasenote.md), also [in a container](docs/docker.md)
- [Agent instructions](AGENTS.md) (Claude Code: [CLAUDE.md](CLAUDE.md))
- [Requirements](docs/requirements.md)
- [Architecture](docs/architecture.md)
- [Roadmap and milestone acceptance criteria](docs/roadmap.md)
- [Quality gates and CI](docs/quality-gates.md)
- [Context engineering](docs/context-engineering.md)
- [Security model](docs/security-model.md) and [security policy](SECURITY.md)
- [Architecture Decision Records](docs/adr/)
- [Milestone reports](docs/reports/) (latest: [LATEST.md](docs/reports/LATEST.md))

## License

[MIT](LICENSE)
