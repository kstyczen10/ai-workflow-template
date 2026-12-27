# ADR-0002: Python toolchain (uv, Ruff, pytest, Hatchling)

- Status: Accepted
- Date: 2026-12-20

## Context

The template needs a reproducible, cross-platform (Windows first) Python setup
with no paid dependencies and a minimal number of tools.

## Decision

- **uv** manages Python versions, the virtual environment and dependencies.
  `uv.lock` is committed. Development tools are declared in the
  `[dependency-groups] dev` table, which uv installs by default.
- **Python 3.12 and 3.13** are supported (`requires-python = ">=3.12"`).
  `.python-version` pins 3.12 for local work so the lowest supported version is
  the default; 3.13 is tested explicitly and in CI.
- **Ruff** is the only linter and formatter. The rule set is a deliberate,
  moderate selection (pycodestyle, Pyflakes, isort, pyupgrade, bugbear,
  bandit, simplify, Ruff-specific) rather than `ALL`.
- **pytest** with **pytest-cov** runs tests and measures coverage. The coverage
  threshold is 90% (line and branch) for `src/releasenote`, enforced by
  `fail_under`. Coverage serves meaningful tests and is not a goal in itself.
- **Hatchling** (>= 1.27, required for the SPDX `license = "MIT"` field) is
  the build backend.
  *Note (M10): for uv, its version and hashes are pinned since [ADR-0018](0018-pinned-build-tools.md).*
- **src layout**: the package lives in `src/releasenote/`.

## Alternatives considered

- **pip + venv + requirements files**: no installation step, but no real
  lockfile and no Python version management.
- **Poetry**: mature, but slower and a heavier tool than needed.
- **Black + isort + Flake8**: three tools where Ruff alone suffices.
- **`uv_build` as the build backend**: tied to uv, and its version range would
  need pinning to a specific uv release. Hatchling is stable and
  backend-neutral. This can be revisited.
- **`coverage run -m pytest` without pytest-cov**: equally valid; pytest-cov
  keeps a single command (`uv run pytest`).

## Consequences

- Contributors must install uv once.
- `uv run <command>` is the single way to run tools locally and in CI.
- Python 3.12 is downloaded by uv when it is not installed on the machine.
