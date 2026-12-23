# Milestone Report: M7 Demo Application `releasenote`

This is the final M7 report. It covers Spec 002 in detail. Spec 001 has its own
[progress report](M7-spec001-progress.md), which stays valid.

## 1. Summary

| Field | Value |
|---|---|
| Milestone | M7 Demo application `releasenote` (Spec 001 and Spec 002) |
| Date | 2026-12-22 |
| Status | Complete; merged by the human on 2026-12-22 (pull request #10, squash `05e32b4`) |
| Branch | `feat/changelog-cli` (Spec 002, merged); Spec 001 merged before (pull request #9, `aab3335`) |
| Reviewer | Three subagents (three rounds); independent review recorded on pull request [#10](https://github.com/kstyczen10/ai-workflow-template/pull/10) (no blocking findings); merged by the human |

`python -m releasenote` reads commit messages from a file or stdin, computes the next
SemVer version and writes a Markdown changelog section [Verified]. It uses the standard
library only and runs no `git` or other process [Verified]. All local gates pass on Windows
with Python 3.12 and 3.13: 1279 tests passed and 6 skipped on each, and line and branch
coverage of `releasenote` is 100% [Verified]. The last review round has no critical, high
or medium findings [Verified]. CI passed 6/6 jobs on Linux and Windows, including the six
Linux-only tests [Verified].

## 2. Objectives and scope

- Objective: implement Spec 002 (`specs/002-changelog-cli/`) as approved at H1 and H2, and
  complete M7.
- H2 correction by the human: input written without `git log -z` is not always reported as
  invalid. With blank lines between the messages it can be read as one commit and give a
  wrong release level. The limit is documented and has regression tests. There is no
  heuristic format detection, and Spec 001 behaviour is unchanged.
- In scope: T-1 to T-15 of `specs/002-changelog-cli/tasks.md`.
- Out of scope: writing `CHANGELOG.md`, tags, calling `git`, a console script, M8.

## 3. Completed tasks

- [x] Spec 001: merged, see the [progress report](M7-spec001-progress.md).
- [x] T-1 to T-6: approval recorded; `messages.py` and `rendering.py`, tests first.
- [x] T-7: renderer check with synthetic texts (section 7).
- [x] T-8 to T-10: command line, exit codes, diagnostics and output errors.
- [x] T-11, T-12: purity checks and user documentation, compared with the code by a test.
- [x] T-13: all gates and mutation checks.
- [x] T-14: three review rounds with all three subagents; final reports stored.
- [x] T-15: this report, `LATEST.md`, the roadmap; protected files confirmed unchanged.

## 4. Files

| Change | Path | Purpose |
|---|---|---|
| Created | `src/releasenote/messages.py` | decode the input and split it into messages |
| Created | `src/releasenote/rendering.py` | group commits, escape text, render the section |
| Created | `src/releasenote/cli.py`, `__main__.py` | command line, exit codes, input and output |
| Created | `tests/test_messages.py`, `test_rendering.py`, `test_cli.py` | tests for the above |
| Created | `tests/fixtures/changelog/` | golden section, a small input, 119 synthetic hostile texts |
| Created | `docs/releasenote.md` | user documentation |
| Created | `docs/adr/0014-changelog-rendering-and-cli-policy.md` | rendering and command-line decisions |
| Created | `specs/002-changelog-cli/` | spec, plan, tasks |
| Created | `docs/reports/M7-reviews/002-*.md` | final review reports |
| Modified | `tests/test_purity.py`, `tests/framework/test_agents.py` | cover the new modules and reports |
| Modified | `README.md`, `docs/architecture.md`, `docs/roadmap.md`, `docs/reports/LATEST.md` | status and links |
| Modified | ADR-0013, Spec 001 documents, `M7-spec001-progress.md` | merge record and approved wording clarifications |

## 5. Decisions

| Decision | Rationale | Alternatives | Record |
|---|---|---|---|
| Explicit `--input-format`, no detection | a guess can hide breaking changes; confirmed at H2 | detect from the content | ADR-0014, REQ-3 |
| Exit codes 0, 2, 3, 4 | scripts can tell "no release" from an error | fewer codes | ADR-0014, REQ-4 |
| Entities for `<`, `>`, `&` | a backslash after a bare URL does not protect them on GitHub (human decision, round 1) | escape after URLs only | REQ-9 |
| Entities for `*`, `_`, `~` too | the same cause gave italics and strikethrough (human decision, round 2) | document it as a limit | REQ-9 |
| Longer list of invisible characters shown as `\[U+XXXX\]` | hidden text in a changelog misleads readers (human decision, round 1) | keep them | REQ-10 |
| Checkboxes and maths on GitHub are known limits | no escape prevents them (human decision, T-7) | change the text | REQ-11 |
| Module named `rendering.py`, not `changelog.py` | a recorded M6 sample needs that name to be free | change the M6 sample | plan |

## 6. Commands executed

| Command | Result | Status |
|---|---|---|
| `uv lock --check` | 20 packages, lock up to date | [Verified] |
| `uv run --locked ruff check` / `ruff format --check` | passed / 101 files formatted | [Verified] |
| `uv run --locked pytest`, in three parallel parts, on 3.12 and 3.13 | 643 + 540 + 96 passed, 6 skipped, on each | [Verified] |
| `uv run --locked python -I scripts/check_coverage.py` | line 100.00%, branch 100.00%, on each | [Verified] |
| pre-commit on all tracked and new files, including gitleaks | passed | [Verified] |
| `check-jsonschema` for the workflow and the Claude Code settings | passed | [Verified] |
| relative-link check | 67 files, no broken links | [Verified] |
| `.claude/review/build_packet.py --base main` (each round) | decision complete, nothing excluded | [Verified] |
| `git log -z --format=%B` of this repository, piped into `python -m releasenote --current 0.0.0` | exit code 0, `0.1.0`, 7 items under "Added"; 1 invalid message reported; same output from a file | [Verified] |

## 7. Tests and quality checks

| Check | Environment | Result | Status |
|---|---|---|---|
| Full suite | Windows 11, Python 3.12 | 1279 passed, 6 skipped | [Verified] |
| Full suite | Windows 11, Python 3.13 | 1279 passed, 6 skipped | [Verified] |
| Line and branch coverage | Windows, 3.12 and 3.13 | 100% / 100% | [Verified] |
| Mutation checks (scratch copy) | Windows, 3.12 | 77 of 79 caught | [Verified] |
| Memory for 10 MiB inputs | Windows, 3.12 | highest measured peak 752 MiB (two million short footers) | [Verified] |
| CI run 51170732102 on `a7239ab` | GitHub Actions | 6/6 jobs passed | [Verified] |
| - Linux, Python 3.12 and 3.13 | ubuntu-latest | 1281 passed, 4 skipped, on each; line and branch coverage 100% | [Verified] |
| - Windows, Python 3.12 and 3.13 | windows-latest | 1279 passed, 6 skipped, on each; line and branch coverage 100% | [Verified] |
| 6 Linux-only tests (`/dev/full`, descriptors closed at start) | CI, Linux, 3.12 and 3.13 | ran and passed | [Verified] |
| CI run 51172931267 on `afa8ce2` (final pull request head) | GitHub Actions | 6/6 jobs passed, same test counts | [Verified] |
| CI run 51190670606 on `main` at `05e32b4` | GitHub Actions | 6/6 jobs passed, same test counts; line and branch coverage 100% | [Verified] |

Evidence for the Linux-only tests: every job collects 1285 tests. The two Linux logs list
exactly four skipped tests, all of them Windows-only (junctions and drive-relative paths,
in `tests/framework/`), and no skipped test in `tests/test_cli.py`. The logs do not list
passed tests by name.

The two surviving mutants loosen the date pattern. They are equivalent, because
`date.fromisoformat` rejects the same inputs afterwards.

### Renderer check (REQ-16)

Renderer: GitHub's Markdown API, `mode: gfm`, 2026-12-22. Only the synthetic texts of
`tests/fixtures/changelog/hostile-texts.json` were sent. No repository content was sent.

| Check | Texts | Result |
|---|---|---|
| 1, 20:06 UTC | `texts`, `automatic` | nothing injected through Markdown syntax; checkboxes and maths still appear |
| 2 | `after_url`, first escaping | **real HTML** after a bare URL: rule changed |
| 3, 20:31 UTC | first three groups, after the first change | no HTML, comment, image or decoded entity |
| 4 | `between_urls` (first 15) | **italics and strikethrough** between two bare URLs: rule changed |
| 5, 20:38 UTC | all four groups (119 texts), final escaping | no HTML, comment, image, italics or strikethrough; bold scopes intact [Verified] |

Check 5 still shows the documented additions of GitHub: automatic links (wrong if the
address contains an escaped character), checkboxes, maths and emoji. The escaping has not
changed since check 5.

**NOT VERIFIED:** `mode: markdown`, GitHub pages with repository context (`@name`, `#123`),
and other renderers.

### Reviews

Findings per round as critical/high/medium/low/info. Coverage was complete each time.

| Reviewer | Round 1 | Round 2 | Round 3 (stored) |
|---|---|---|---|
| [code-reviewer](M7-reviews/002-code-reviewer.md) | 0/0/0/5/1 | 0/0/1/1/1 | 0/0/0/3/1 |
| [security-reviewer](M7-reviews/002-security-reviewer.md) | 0/1/0/3/1 | 0/0/1/1/2 | 0/0/0/1/1 |
| [qa-engineer](M7-reviews/002-qa-engineer.md) | 0/0/4/6/1 | 0/0/0/5/2 | 0/0/0/3/3 |

Critical findings: none. High findings: one, security round 1 (HTML after a bare URL). It
was confirmed with check 2, fixed with entities, and confirmed as fixed with checks 3 and 5.

## 8. Security considerations

- [Verified] Commit text is treated as untrusted. In the renderer check it created no HTML,
  link target, image or heading; automatic links are a documented limit.
- [Verified] Diagnostics contain printable ASCII only, so commit text and file names cannot
  control the terminal or forge a line.
- [Verified] Input is limited to 10 MiB and 100 000 messages, and reading stops one byte
  after the limit.
- [Verified] The import check allows only named standard-library modules. The check for
  dynamic code is a guard against mistakes, not a sandbox.
- [Verified] `.claude/`, `.github/`, `pyproject.toml`, `uv.lock`, `.pre-commit-config.yaml`,
  `AGENTS.md`, `CLAUDE.md` and `scripts/` are unchanged against `main`. No dependency,
  permission, hook or gate was changed.
- [Verified] The stored review reports pass `validate()` and needed no redaction.

## 9. Errors and fixes

| Error | Cause | Fix |
|---|---|---|
| HTML could survive after a bare URL (high, security round 1) | GitHub takes the backslash as part of the address | entities for `<`, `>`, `&` |
| Italics and strikethrough between two bare URLs (medium, security and code round 2) | GitHub trims the character from the address but not the backslash | entities for `*`, `_`, `~` |
| 40 s for 10 MiB of `<` (own measurement) | `str.translate` is quadratic when most characters get longer | one regular expression, 1.7 s |
| Exit code 120 after a write error at the flush | Python flushes the failed stream again at exit | the failed stream is closed |
| `2026-12-22` was written as `2026\-12-22` | start-of-text rule too wide | narrower pattern, test |
| A part of a non-blocking input could be taken for all of it (round 1; files in round 2) | one `read` call | read loop; missing data is an error |
| Ctrl+D needed twice in a terminal (low, code round 2) | the loop waited for a second end of file | a terminal ends at the first one |
| An M6 test failed | the new `changelog.py` collided with a recorded sample | renamed to `rendering.py` |
| Test gaps (QA, all rounds) | weak or missing assertions | tests added |

## 10. Deviations from the specification

- The spec was amended after approval, each time after asking the human: known limits
  (T-7), entities and the invisible list (round 1), more entities (round 2).
- REQ-2 and AC-2 now also describe input in parts, non-blocking input and terminals. This
  behaviour came from review findings; the human approved the wording at H3.
- The plan named the module `changelog.py`; it is `rendering.py` (section 5).

## 11. Known limitations and technical debt

- Without `-z`, several messages separated by blank lines can be read as one commit. The
  release level can be wrong, there is no warning, and `--strict` does not help.
- GitHub adds automatic links, mentions, issue references, emoji, checkboxes and maths.
- `snake_case` is `snake&#95;case` in the Markdown source; the rendered page is normal.
- Some blank-looking or invisible characters outside the fixed list are kept.
- A terminal that another process made non-blocking can deliver only a part of the input
  (round 3, low; documented in the code).
- Memory use can reach several hundred MiB at the size limit (752 MiB measured on Windows).
  Carried forward to M8: a container with a lower memory limit could be stopped on such an
  input, so M8 should test inputs at the limit (see the roadmap).
- The fixes after round 3 changed tests, documents and one docstring, not behaviour. The
  gates and mutants cover them, but no reviewer subagent has seen them.

## 12. Acceptance criteria

| Criterion (roadmap) | Status | Evidence |
|---|---|---|
| Standard library only; no runtime dependencies | Met | `dependencies = []`, `tests/test_purity.py` |
| Coverage >= 90% (line and branch), edge cases tested | Met locally | 100% / 100%, locally and in CI |
| Spec, plan, tasks and a pull request reviewed by the subagents | Met | reviews done; pull requests #9 and [#10](https://github.com/kstyczen10/ai-workflow-template/pull/10) merged after independent review |
| No `git` or subprocess; input from a file or stdin | Met | `tests/test_purity.py`, `tests/test_cli.py` |

| Criterion (Spec 002) | Status | Evidence |
|---|---|---|
| AC-1 to AC-3, AC-5 to AC-8, AC-10 to AC-13 | Met | test suite [Verified] |
| AC-4 | Met | Windows, and Linux in CI, including `/dev/full` and closed descriptors [Verified] |
| AC-9 | Met | test suite and renderer check 5 [Verified] |
| AC-14 | Met | local gates and CI [Verified] |
| AC-15 | Met | stored reports, `test_m7_review_reports` [Verified] |
| AC-16 | Met | renderer check recorded; independent review before the merge [Verified] |
| AC-17 | Met | this report; protected files unchanged [Verified] |

## 13. Git status

| Field | Value |
|---|---|
| Branch | `feat/changelog-cli` |
| Base | `main` at `aab3335` |
| Commits in this milestone | `aab3335` (Spec 001, merged); `05e32b4` (Spec 002, squash of `a7239ab` and `afa8ce2`) |
| Working tree | clean at the merge |
| Pushed | yes; pull request [#10](https://github.com/kstyczen10/ai-workflow-template/pull/10), merged 2026-12-22T22:49:54Z by the human |

The tree of `05e32b4` is identical to `afa8ce2` [Verified]. The independent review ran its own
23 assertions on Linux with Python 3.12; it did not repeat the full test suite or the
renderer check, and says so.

## 14. Recommended next steps

1. M8 Docker, only after separate approval, including the memory consideration of
   section 11.

## 15. Items requiring human approval

- [x] H3 (approved 2026-12-22): commit, push and pull request for Spec 002, and the REQ-2
      and AC-2 wording.
- [x] H4: independent review and merge of the pull request (human, 2026-12-22).
- [ ] Carried over: the M5 manual scenarios; owner steps (enable private vulnerability
      reporting; delete the scratch folders).
