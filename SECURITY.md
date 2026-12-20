# Security Policy

## Reporting a vulnerability

Please do not report security problems in public issues or pull requests.

Use GitHub's private vulnerability reporting for this repository
(**Security** tab, **Report a vulnerability**). Include:

- what is affected (file, configuration, workflow),
- steps to reproduce, using harmless test data only,
- the impact you expect.

If private reporting is not available, open an issue that only asks for a private
contact channel, without any details of the problem.

Never include real credentials, tokens or personal data in a report. If a secret
was exposed, revoke or rotate it first, then report.

This is a template maintained on a best-effort basis; there is no guaranteed
response time.

## Supported versions

Only the latest commit on `main` is supported. There are no releases yet.

## Scope

In scope:

- agent configuration (`.claude/`, `AGENTS.md`, `CLAUDE.md`) that could let an agent
  read secrets, change history, merge, or reach the network without approval;
- CI workflows, pre-commit configuration and dependency pinning;
- the demo application `releasenote`.

Out of scope: behaviour of Claude Code, GitHub, uv or other third-party tools
themselves; report those to their maintainers.

## How this repository handles security

See [docs/security-model.md](docs/security-model.md) for the permission policy,
its documented limitations, and how it is verified; and
[docs/quality-gates.md](docs/quality-gates.md) for secret scanning and CI.
