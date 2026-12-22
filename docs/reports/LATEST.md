# Latest Milestone: M7 Demo Application `releasenote` (awaiting H4)

- Date: 2026-12-22
- Status: Spec 001 merged by the human as `aab3335` ([#9](https://github.com/kstyczen10/ai-workflow-template/pull/9)). Spec 002 (Markdown changelog and CLI) implemented and reviewed on `feat/changelog-cli`; H3 approved, commit `a7239ab`, pull request [#10](https://github.com/kstyczen10/ai-workflow-template/pull/10) open and **not merged**.
- Report: [M7-demo-application.md](M7-demo-application.md); Spec 001: [M7-spec001-progress.md](M7-spec001-progress.md); reviews in [M7-reviews/](M7-reviews/).
- Previous: [M6-subagents.md](M6-subagents.md) (merged, PR #8, `7cd1b00`).

## Outcome (Spec 002)

- `python -m releasenote --current X.Y.Z [FILE]` turns commit messages into a changelog section. Exit codes: 0 release, 2 error, 3 no release, 4 invalid message with `--strict`. See [releasenote.md](../releasenote.md) and [ADR-0014](../adr/0014-changelog-rendering-and-cli-policy.md).
- Without `git log -z`, messages can be merged into one commit and give a wrong release level. This is a documented limit with regression tests; there is no format detection.
- `<`, `>`, `&`, `*`, `_` and `~` are written as entities, because a backslash after a bare URL does not protect them on GitHub (human decisions after review rounds 1 and 2).

## Verified

- 1279 tests passed and 6 skipped on Windows with Python 3.12 and with 3.13; line and branch coverage 100%. 77 of 79 mutants caught; the other two are equivalent.
- CI run 51170732102 on `a7239ab`: 6/6 jobs passed. Linux: 1281 passed, 4 Windows-only tests skipped, with 3.12 and 3.13. All 6 Linux-only tests (full disk, streams closed at start) ran and passed.
- Lockfile, Ruff, pre-commit (gitleaks), workflow and settings schemas, and links pass.
- Three review rounds with all three subagents. One high finding (HTML after a bare URL), fixed. The last round has no critical, high or medium findings.
- GitHub's renderer (`mode: gfm`, 119 synthetic texts, final escaping): commit text creates no HTML, image, italics or strikethrough.
- `.claude/`, `.github/`, `pyproject.toml`, `uv.lock`, `.pre-commit-config.yaml`, `AGENTS.md`, `CLAUDE.md`, `scripts/` and the Spec 001 code are unchanged.

## NOT VERIFIED

- Peak memory on Linux (752 MiB was measured on Windows only).
- GitHub rendering with repository context (mentions, issue references) and other renderers.
- Carried over: the M6, M5 and M4 items in [M6-subagents.md](M6-subagents.md).

## Awaiting human approval

1. H4: independent review and merge of the Spec 002 pull request (human only).
2. Start of M8. Consider the measured peak memory (752 MiB for a 10 MiB input, on Windows) when testing the container; see the [roadmap](../roadmap.md).
3. Carried over: the M5 manual scenarios; owner steps (enable private vulnerability reporting; delete scratch folders).
