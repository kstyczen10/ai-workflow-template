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

Only the latest release and the latest commit on `main` are supported, on a best-effort basis. A fix comes to `main` first and is part of
the next version; older versions do not get it. An update of the container's base image is handled in the same way.

Projects made from this template are not updated automatically: watch the releases of this repository and take over the fixes that you
need.

## Scope

In scope:

- agent configuration (`.claude/`, `AGENTS.md`, `CLAUDE.md`) that could let an agent
  read secrets, change history, merge, or reach the network without approval;
- CI workflows, pre-commit configuration and dependency pinning;
- the demo application `releasenote`;
- the `Dockerfile`, `.dockerignore`, `docker/build-constraints.txt` and the container image that is built from them. The image is not
  published.

Out of scope: behaviour of Claude Code, GitHub, uv, Docker or other third-party tools
themselves, and the contents of the official Python base image (Debian, Python, pip); report those
to their maintainers. An outdated or wrong pin of that image in this repository is in scope.

## How this repository handles security

See [docs/security-model.md](docs/security-model.md) for the permission policy,
its documented limitations, and how it is verified; and
[docs/quality-gates.md](docs/quality-gates.md) for secret scanning and CI.
