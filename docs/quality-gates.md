# Quality Gates

How changes are checked before they reach `main`. Level L0 (agent hooks) exists
since M4, and L3 (AI review, advisory) since M6: [agents.md](agents.md). See also [architecture.md](architecture.md).

## L0: Claude Code hooks (`.claude/hooks/`)

Run by Claude Code during agent work, not by Git or CI. `guard_shell.py` and
`protect_paths.py` block dangerous shell commands and protected paths (fail-closed);
`format_python.py` runs `ruff format` on edited Python files (fail-open). CI runs
their tests in `tests/framework/` on Windows and Linux. Details and limits:
[security-model.md](security-model.md), [ADR-0010](adr/0010-claude-code-hooks.md).

## Local commands

| Purpose | Command |
|---|---|
| Install exactly the locked environment | `uv sync --locked` |
| Lint | `uv run --locked ruff check` |
| Format check | `uv run --locked ruff format --check` |
| Tests with coverage gate | `uv run --locked pytest` |
| Tests on a specific Python | `uv run --locked --python 3.13 pytest`; then `uv sync --locked`, or the commit hook fails on Windows |
| Refresh the installed package after a change of `__version__` ([releasing.md](releasing.md)) | `uv sync --locked --reinstall-package releasenote` |
| Line and branch coverage, each >= 90% (after a full pytest run) | `uv run --locked python -I scripts/check_coverage.py` |
| Install the pre-commit hook (once per clone) | `uv run --locked pre-commit install` |
| Run all pre-commit hooks on all files | `uv run --locked pre-commit run --all-files` |

`--locked` makes uv fail if `uv.lock` does not match `pyproject.toml`, instead
of silently updating the lockfile.

## L1: pre-commit (`.pre-commit-config.yaml`)

| Hook | Purpose |
|---|---|
| `check-yaml`, `check-toml` | Configuration files parse |
| `check-merge-conflict` | No conflict markers |
| `check-case-conflict`, `check-illegal-windows-names` | File names work on Windows, Linux and macOS |
| `check-added-large-files` | No newly added files over 500 KB (existing files are not rechecked; add `--enforce-all` for a repository-wide cap) |
| `end-of-file-fixer`, `trailing-whitespace`, `mixed-line-ending` | Consistent whitespace and LF endings |
| `no-commit-to-branch` | No direct commits to `main` |
| `gitleaks` | Secret scan of staged changes |
| `ruff-check`, `ruff-format` | Ruff from `uv.lock` (single version source) |

The Gitleaks hook builds Gitleaks from source, so pre-commit downloads a Go
toolchain into its own cache on first use. No system-wide installation is made.

## L2: GitHub Actions (`.github/workflows/ci.yml`)

| Job | Runs on | Checks |
|---|---|---|
| `quality` | Ubuntu | `uv lock --check`, Ruff lint and format, pre-commit hygiene hooks |
| `test` | `{ubuntu, windows} x {3.12, 3.13}` | Interpreter version, `pytest` with coverage gate, separate line and branch coverage check |
| `docker` | Ubuntu | Docker build checks, image build and container tests for `linux/amd64` ([docker.md](docker.md)); a skipped test fails |
| `secret-scan` | Ubuntu | Gitleaks over the full git history, binary verified by SHA-256 |

Security properties:

- Workflow token permissions are `contents: read`.
- External actions are pinned to full commit SHAs with the tag in a comment.
- `actions/checkout` runs with `persist-credentials: false`.
- No repository secrets or paid services are needed.
- uv is pinned to an exact version in the workflow.

The container tests (`tests/container/`) need Docker and run only with `RELEASENOTE_IMAGE`.
Elsewhere they are one visible skip. With Docker on Linux:

```shell
docker build --platform linux/amd64 --tag releasenote:local .
RELEASENOTE_IMAGE=releasenote:local uv run --locked pytest tests/container --no-cov
```

## Coverage

Two gates apply to the `releasenote` package (Spec 001, REQ-9):

- `fail_under = 90` in `pyproject.toml`: coverage.py's combined figure for
  statements and branches, checked by `pytest` itself.
- `scripts/check_coverage.py` (M7): line coverage and branch coverage, each at
  least 90%, from `build/coverage.json` (written by every `pytest --cov` run). It
  runs in every CI test job after pytest. A missing, malformed or inconsistent
  report fails with exit code 2 and is never treated as a pass. Run it locally
  after a full test run; a partial run (`pytest -k`) writes a partial report.

These gates are only as meaningful as the tests behind them: tests must assert
behaviour, not merely execute lines. Spec 001 targets 100% line and branch
coverage of `commits.py` and `version.py`. Hook scripts are outside
the gate's scope; their behaviour is covered by `tests/framework/` (including mutation
checks recorded in the M4 report).

## Time targets (NFR-07)

Targets from [requirements.md](requirements.md), compared with measurements on 2026-12-24 (hooks, CI) and 2026-12-25 (local gate):

| Target | Measured | State |
|---|---|---|
| Hooks < 2 s | 0.17 to 0.25 s per call on a Windows laptop, through the registered command; a test enforces the limit | met |
| Local full gate < 5 min | 200 s (median of five runs, 199 to 206 s) on the same laptop | met |
| CI < 5 min | 278 s on `main` (run 51479681756), 182 s on the last pull request run before it; 491 s once, when the Windows jobs waited about 405 s for a machine | met, with an exception accepted at H3 of M8 |

**Local full gate** means every command in the table "Commands" of [AGENTS.md](../AGENTS.md), one after another, with the tests on both Python
versions. It does not include the container tests, which run in CI. The target applies to one gate on an otherwise idle computer, after the
first downloads.

The target was 30 s until M10 and was never met with the present tests. It was changed to a realistic value; the gate did not become
faster, and no test, threshold or check was removed. The measurements and reasons are in [ADR-0017](adr/0017-local-gate-time-target.md).

About 95% of the time goes to the two test runs. The slowest tests create real Git repositories and start real processes, which is also their
value. For a quick answer while you work, run a part, for example
`uv run --locked pytest tests/test_smoke.py --no-cov`; the full gate stays required before a commit. Run only one gate at a time: some
tests have a time limit and can fail on a busy computer.

Faster tests, for example in parallel, are deferred to a future version.

## Reproducibility limits

- `uv.lock` pins every Python package used in development and CI.
- The build backend (`hatchling>=1.33.0`, raised by Dependabot in PR #3) has only a lower bound; builds use the
  newest matching Hatchling at build time. This is accepted until releases are
  published; it can be tightened with an upper bound or uv's build constraints.
  The Docker build already uses exact versions with hashes (`docker/build-constraints.txt`).
- The uv version in CI is pinned in the workflow; locally, any uv able to read
  `uv.lock` works.

## Manual GitHub settings (not stored in the repository)

Branch protection cannot be configured from files in the repository. A
repository administrator should protect `main`:

1. Require a pull request before merging.
2. Require these status checks to pass (exact job names):
   `Lint, format and hygiene`, `Secret scan (full history)`,
   `Test (ubuntu-latest, Python 3.12)`, `Test (ubuntu-latest, Python 3.13)`,
   `Test (windows-latest, Python 3.12)`, `Test (windows-latest, Python 3.13)`,
   `Docker image (build and test)`.
3. Block force pushes and deletions, and do not let administrators bypass these rules. Otherwise the owner can still
   push to `main` by accident.
4. With a single maintainer, do not require an approving review count that
   the maintainer cannot satisfy (GitHub does not allow approving your own pull
   request). Human review remains required by project policy.

Renaming a CI job changes its check name; update the required checks accordingly.

Python versions in the CI matrix are pinned to the minor version only; runners
may provide different patch releases (for example, run 1 used 3.12.10 on
Windows and 3.12.16 on Ubuntu).
