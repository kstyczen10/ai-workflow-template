# ADR-0003: Demo application `releasenote`

- Status: Accepted
- Date: 2026-12-20

## Context

The framework must be demonstrated and verified on a real application. The
application should be small enough not to overshadow the framework, yet rich
enough to exercise specs, testing, QA and security review.

## Decision

Build `releasenote`, a command-line tool that:

1. reads commit messages in the Conventional Commits format from a file or stdin,
2. computes the next Semantic Versioning version,
3. renders a Markdown changelog section.

Constraints:

- Standard library only; no runtime dependencies.
- Deterministic core logic as pure functions (text in, version and Markdown out).
- Does not invoke `git` or any subprocess; input comes only from a file or stdin.
- No network access and no paid API.

## Alternatives considered

- **Unit converter or to-do CLI**: too trivial; little for security review.
- **REST API (e.g. FastAPI)**: adds dependencies and a server; more of the
  repository would be about the application than about the framework.

## Consequences

- Rich, deterministic edge cases for QA: `BREAKING CHANGE` footers, `feat!:`,
  `0.x` versions, malformed commits, empty input, Unicode.
- Input validation is a meaningful security review topic.
- The tool can generate this template's own `CHANGELOG.md` at release v1.0.0.
- M0 contains only the package skeleton; functionality arrives in M7.
