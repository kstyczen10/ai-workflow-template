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

Targets from [requirements.md](requirements.md), compared with measurements on 2026-12-24 (hooks, CI) and 2026-12-25 (local gate, and the CI run of 349 s):

| Target | Measured | State |
|---|---|---|
| Hooks < 2 s | 0.17 to 0.25 s per call on a Windows laptop, through the registered command; a test enforces the limit | met |
| Local full gate < 5 min | 200 s (median of five runs, 199 to 206 s) on the same laptop | met |
| CI < 5 min | 278 s on `main` (run 51479681756), 182 s on the last pull request run before it; 491 s once, when the Windows jobs waited about 405 s for a machine; 349 s once on `main` (run 51719315185), when they waited 259 s, accepted by the owner on 2026-12-26 as an exception for this one run | met, with an exception accepted at H3 of M8 |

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
- For uv, the seven packages that build the project today are pinned with hashes in `pyproject.toml`, see [Build tools](#build-tools). Until M10
  they were not: each build outside Docker took the newest Hatchling, which was accepted "until releases are published".
- The uv version in CI is pinned in the workflow. Locally, uv 0.12.16 or later is needed, because older versions cannot read these pins.

## Build tools

`uv sync` and `uv run` build this project, so they download and run a build backend. Its version is not in the package list of `uv.lock`. The setting
`build-constraint-dependencies` in `pyproject.toml` pins the seven build dependencies known today to exact versions and hashes; `uv.lock` holds a copy, and
`uv lock --check` compares both. If the project has a Docker image, its build uses the same versions and hashes in `docker/build-constraints.txt`, without `editables`,
which only an editable installation needs. The image build reads only that file, so an error in it stops the build. Reasons: [ADR-0018](adr/0018-pinned-build-tools.md).

**Limits:**

- Only uv reads these pins. `pip install .`, `python -m build` and other tools take the newest Hatchling that `[build-system]` allows. So does pip for a source
  archive of the project.
- uv checks the hashes when it downloads build dependencies. According to its documentation, `--require-build-hashes` does not check installed packages and wheels
  built earlier, and does nothing when build isolation is off.
- The list is not a guarantee for the future. If a later version needs another package, uv downloads it without a pin and without a message. The test compares
  the pins with a fixed list of names, so only the command in step 5 below finds a new package.
- `--require-build-hashes` refuses to download a build dependency without a hash. uv calls it experimental, so it is not switched on.

**Dependabot.** Seen: it raised the lower bound in `[build-system]` (PR #3), before the pins existed. Tested by hand: with a lower bound above the pin, `uv sync` fails.
Expected, but not seen yet: CI fails for such a pull request until somebody updates the pins. Whether Dependabot can update them itself is not known.

**Update by hand.** Use uv 0.14.0, the tested version. The project itself works with uv 0.12.16, but step 5 needs uv 0.13.0 or later.

1. Write `hatchling==X.Y.Z` and `editables`, each on its own line, into a file `in.txt` outside the repository.
2. Run `uv pip compile --universal --no-annotate --generate-hashes --python-version 3.12 in.txt`.
3. Copy versions and hashes into `pyproject.toml`, and all except `editables` into `docker/build-constraints.txt`, if you have it. If a package is new or gone, change
   the lists in `tests/test_build_constraints.py` and `tests/test_docker_files.py` too.
4. Run `uv lock`.
5. Check that every build dependency has a hash, with new downloads and your distribution name:

   ```shell
   uv sync --locked --no-cache --reinstall-package releasenote --require-build-hashes --preview-features build-dependency-hashes
   ```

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
