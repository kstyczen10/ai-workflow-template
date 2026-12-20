# ADR-0007: Continuous integration and secret scanning

- Status: Accepted
- Date: 2026-12-20

## Context

M1 adds automated gates. Requirements: Windows and Linux on Python 3.12 and
3.13, reproducible installs, least privilege, no paid services or repository
secrets, and secret scanning both locally and in CI.

## Decision

1. **GitHub Actions**, one workflow with three jobs: `quality` (lockfile, Ruff,
   hygiene hooks), `test` (OS x Python matrix) and `secret-scan`.
2. **Pin everything that runs code**: external actions by full commit SHA,
   pre-commit hooks by frozen SHA, uv by exact version, Python packages by
   `uv.lock`, and installs with `uv sync --locked`.
3. **Least privilege**: workflow permissions `contents: read`;
   `persist-credentials: false` on checkout.
4. **Gitleaks** for secret scanning:
   - locally through its official pre-commit hook (staged changes);
   - in CI as the official release binary, verified against a pinned SHA-256,
     scanning the full git history.
5. **pre-commit as a locked development dependency** (`uv run --locked
   pre-commit`), so its version and its own dependencies come from `uv.lock`.
6. **Ruff via local pre-commit hooks** that call `uv run --locked ruff`, so
   Ruff has one version source (`uv.lock`) instead of a second pin.
7. **Dependabot** for GitHub Actions, uv and pre-commit, weekly, grouped.

## Alternatives considered

- **`gitleaks/gitleaks-action`**: adds a third-party action and a token with
  pull request API access; the release binary needs neither.
- **`astral-sh/ruff-pre-commit`**: a second Ruff version pin that can drift
  from `uv.lock`.
- **pre-commit through `uvx` without a lock**: its dependencies would float.
- **Testing the scanner by pushing a fake secret to a branch**: publishes a
  token-like string; replaced by a synthetic fixture in an isolated local
  repository.
- **Tag pins (`@v7`)** for actions: tags are mutable; SHAs are not.

## Consequences

- Development environment gains pre-commit and its dependencies (locked).
- The Gitleaks pre-commit hook downloads a Go toolchain into the pre-commit
  cache on first run.
- The uv version and the Gitleaks version and checksum in the workflow are not
  updated by Dependabot and must be bumped deliberately.
- Branch protection is a manual repository setting (documented in
  [quality-gates.md](../quality-gates.md)).
