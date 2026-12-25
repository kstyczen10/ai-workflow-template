# Requirements

Status: **Approved** (Phase 01, 2026-12-20).

This document records the functional and non-functional requirements of the
AI Workflow Template. Architecture is described in [architecture.md](architecture.md),
delivery order and per-milestone acceptance criteria in [roadmap.md](roadmap.md).

## Purpose

The repository is a reusable, open-source template for AI-assisted software
development with Claude Code (and other coding agents via `AGENTS.md`). It also
serves as a technical portfolio project.

Guiding principle: **every framework element must be demonstrated and verified
on the demo application.** Anything that cannot be shown working or checked by a
test is not part of v1.0.0.

## Approved technical decisions

| Area | Decision | Record |
|---|---|---|
| Language | Python | [ADR-0002](adr/0002-python-toolchain.md) |
| Python versions | 3.12 and 3.13 | [ADR-0002](adr/0002-python-toolchain.md) |
| Environment and dependencies | uv | [ADR-0002](adr/0002-python-toolchain.md) |
| Tests | pytest, coverage >= 90% for demo core code | [ADR-0002](adr/0002-python-toolchain.md) |
| Lint and format | Ruff | [ADR-0002](adr/0002-python-toolchain.md) |
| Demo application | `releasenote` | [ADR-0003](adr/0003-demo-application-releasenote.md) |
| Agent roles | Main session + three read-mostly subagents | [ADR-0004](adr/0004-agent-role-model.md) |
| Security model | Layered permissions, human approval gates | [ADR-0005](adr/0005-security-and-approval-model.md) |
| Milestone reporting | Mandatory report per milestone + `LATEST.md` | [ADR-0006](adr/0006-milestone-reporting.md) |
| CI | GitHub Actions | [roadmap.md](roadmap.md) (M1) |
| Containers | Docker | [roadmap.md](roadmap.md) (M8) |
| License | MIT, Krystian Styczeń, 2026 | [LICENSE](../LICENSE) |
| Documentation language | English | - |

## Functional requirements

| ID | Requirement |
|---|---|
| FR-01 | Spec-Driven workflow `spec -> plan -> tasks -> implementation -> review`, with templates in `specs/_template/`. |
| FR-02 | `AGENTS.md` holds tool-agnostic instructions (commands, conventions, structure). `CLAUDE.md` imports it and adds only Claude Code specifics. |
| FR-03 | Three subagents with documented boundaries: `code-reviewer`, `security-reviewer`, `qa-engineer`. |
| FR-04 | At least three skills supporting the workflow (spec, ADR, pull request). |
| FR-05 | Hooks that block dangerous shell commands, protect sensitive paths and format Python files. |
| FR-06 | A committed permission model (`allow` / `ask` / `deny`) with no unrestricted mode. |
| FR-07 | CI pipeline: lint, format check, tests with coverage on Windows and Linux; Docker build on Linux (the image is a Linux container; clarified in Spec 003). |
| FR-08 | A working demo application built with this workflow, with traceable specs and pull requests. |
| FR-09 | Optional MCP integration, documented as an example and disabled by default ([mcp.md](mcp.md)). |
| FR-10 | Documentation on how to adapt the template to another project ([customization.md](customization.md)). |
| FR-11 | Every milestone ends with a report in `docs/reports/` and an updated `LATEST.md` ([ADR-0006](adr/0006-milestone-reporting.md)). |

## Non-functional requirements

| ID | Requirement | Measure |
|---|---|---|
| NFR-01 | Cross-platform | CI green on `windows-latest` and `ubuntu-latest` |
| NFR-02 | No paid dependencies | Full CI passes with no repository secrets or API keys |
| NFR-03 | Reproducibility | Committed `uv.lock`; Docker image builds in CI |
| NFR-04 | Token efficiency | `CLAUDE.md` + `AGENTS.md` <= 200 lines combined |
| NFR-05 | Security | Zero secrets in the repository (secret scanning in pre-commit and CI) |
| NFR-06 | Maintainability | Every hook has tests; every key decision has an ADR |
| NFR-07 | Fast feedback ([ADR-0017](adr/0017-local-gate-time-target.md)) | Hooks < 2 s, local full gate < 5 min, CI < 5 min |

## Out of scope for v1.0.0

- Multi-agent orchestration frameworks (LangGraph, CrewAI) or a custom agent runtime.
- Mandatory MCP servers.
- Running Claude in CI (requires a paid API key; may be documented as optional).
- `Makefile` (not native on Windows), Kubernetes, automated release tooling.
- Static type checking (candidate for after v1.0.0).

## Verification policy for native Claude Code features

Native Claude Code formats (`CLAUDE.md` imports, `.claude/settings.json`
permission rules, hooks, subagent and skill frontmatter, `.mcp.json`) change
over time. Before any of them is implemented, its format is checked against the
official Claude Code documentation and the checked version is noted in the
milestone's pull request. Items not yet verified are marked **[VERIFY]** in the
documentation.
