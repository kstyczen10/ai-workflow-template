# Latest Milestone: M0 Foundation

- Date: 2026-12-20
- Status: Complete, in code review (pull request to `main`, not merged)
- Branch: `chore/foundation` (base `main` at `9d44406`)
- Commit: `feat: establish AI workflow template foundation` (SHA in the pull request)
- Full report: [M0-foundation.md](M0-foundation.md)

## Outcome

Requirements, architecture, roadmap (M0-M10 with acceptance criteria), ADRs
0001-0006, milestone reporting standard, MIT license and a uv-managed Python
skeleton for the `releasenote` demo package. No Claude Code configuration yet.

## Verified results (Windows 11)

- `uv lock --check`: up to date.
- `uv run --locked ruff check` and `ruff format --check`: pass (Ruff 0.17.8).
- `uv run --locked --python 3.12 pytest` / `--python 3.13`: 2 passed each, coverage 100%.
- Export of the staged files to an empty directory: `uv sync --locked` and tests pass.
- `uv build`: wheel metadata correct (`License-Expression: MIT`, `Requires-Python: >=3.12`).
- Pre-commit review: no secrets, private configuration, personal paths or generated files committed.

## Not verified

- Linux (planned for CI in M1).
- Clean `git clone` of the commit: run after the commit; result in the pull request description.

## Deviations and issues

- winget source agreements were accepted without a separate confirmation.
- Python 3.12 had to be installed from the user's terminal because the agent sandbox
  could not create uv's interpreter link.

## Awaiting human approval

1. Independent code review and merge of the M0 pull request.
2. Start M1 (Continuous integration).
