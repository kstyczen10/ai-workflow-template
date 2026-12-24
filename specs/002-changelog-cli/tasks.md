# Tasks 002: Markdown changelog and command-line interface

- Status: Done
- Feature: 002-changelog-cli
- Plan: [plan.md](plan.md)

## Tasks

Each implementation task writes its tests first (they must fail), then the code,
then runs the quality gate. Tests name the acceptance criteria they cover.

- [x] T-1 (REQ-13, REQ-17, AC-13, AC-17): After H2, record the approval, set ADR-0014 to `Accepted`, and add the new modules to `docs/architecture.md`.
- [x] T-2 (REQ-2, AC-2): Create `messages.py` with the limits, `InputError` and `decode_input` (strict UTF-8, one leading mark removed, offsets in the original bytes).
- [x] T-3 (REQ-2, REQ-3, AC-2, AC-3): Add `split_messages` for `nul` and `lines` (blank messages skipped, message limit).
- [x] T-4 (REQ-9, REQ-10, AC-9, AC-10): Create `rendering.py` with `escape_text` (whitespace set, escaped characters, start of text, invisible characters), including the property tests, and the synthetic fixture `hostile-texts.json`.
- [x] T-5 (REQ-7, REQ-8, AC-7, AC-8): Add `group_commits` and the items with nested breaking values.
- [x] T-6 (REQ-6, REQ-12, AC-6, AC-12): Add `render_section` (heading, blank lines, final line break) and the golden file.
- [x] T-7 (REQ-16, AC-16): Run the renderer check on the synthetic fixture only, as described in the plan, and keep the result for the M7 report. Record it as NOT VERIFIED with the reason if it cannot be completed. Stop and ask if it shows that the escaping rules must change.
- [x] T-8 (REQ-1, REQ-6, AC-1, AC-6): Create `cli.py` and `__main__.py` with option parsing, version and date checks, help, and reading from a file or stdin.
- [x] T-9 (REQ-4, REQ-5, AC-4, AC-5): Add the outcome order, exit codes, strict mode and ASCII-only diagnostics.
- [x] T-10 (REQ-4, REQ-12, AC-4, AC-12): Add the output functions (bytes, flush, close after a failure, stderr failures ignored) with in-process and real-process tests, and the determinism tests.
- [x] T-11 (REQ-13, AC-13): Extend `tests/test_purity.py` with the allowlists for the new modules and the size-limit test.
- [x] T-12 (REQ-11, REQ-17, AC-11): Write `docs/releasenote.md`, link it from `README.md` (also correcting its outdated status line), and add the test that compares it with the code.
- [x] T-13 (REQ-14, AC-14): Run all gates on Python 3.12 and 3.13, the separate coverage check, the schema and link checks, and the mutation checks of the plan. Confirm that every edge case has a test.
- [x] T-14 (REQ-15, AC-15): Build the review packet and run `code-reviewer`, `security-reviewer` and `qa-engineer`. Fix the findings, repeat after substantive fixes, store the sanitised reports, and extend the report test.
- [x] T-15 (REQ-16, REQ-17, AC-16, AC-17): Write the final M7 report, including everything NOT VERIFIED; update `LATEST.md` and the roadmap; confirm that protected files are unchanged. Ask for H3 (commit, push, pull request). The independent review and the merge stay with the human (H4).

## Quality gate

Run after every task, from `AGENTS.md`:

- `uv run --locked ruff check`
- `uv run --locked ruff format --check`
- `uv run --locked pytest`

## Progress log

- 2026-12-22: Spec 002 approved (H1) with clarifications, which are now in the spec. Plan, tasks and ADR-0014 drafted for H2. No code written.
- 2026-12-22: H2 approved with a correction about input written without `-z`; spec, plan and ADR-0014 corrected. T-1 done.
- 2026-12-22: T-2 to T-6 done, tests first. A start-of-text rule that also changed `2026-12-22` was found and fixed with a test.
- 2026-12-22: T-7 done: one call to GitHub's Markdown API (`mode: gfm`) with the 54 hostile and 8 automatic synthetic texts. No link, image, HTML, heading or list was injected through Markdown syntax. Checkboxes and maths still appear on GitHub; stopped and asked, and the human chose to document them as known limits (REQ-11).
- 2026-12-22: T-8 to T-12 done, tests first. The missing `-z` ambiguity has regression tests.
- 2026-12-22: T-13 done: all gates pass on Python 3.12 and 3.13 (1232 passed, 5 Linux-only tests skipped on Windows); line and branch coverage 100%. 65 of 67 mutants caught; the two survivors (date pattern) are equivalent, because `date.fromisoformat` rejects the same inputs. Two test gaps found and closed (file one byte too large, DEL in diagnostics).
- 2026-12-22: T-14 review round 1 (all three subagents, complete packet): security review blocking (high: a tag directly after a bare URL survived on GitHub, because GitHub takes the backslash as part of the address). Confirmed with a second synthetic renderer check. Stopped and asked; the human approved entities for `<`, `>` and `&`, and a longer list of invisible characters.
- 2026-12-22: Round 1 fixes: entities, invisible list, stdin read in a loop, dynamic-code check for the command line, 10 test gaps, documentation. Found while measuring memory: `str.translate` took 40 s for 10 MiB of `<`; replaced by a linear regular expression. The third renderer check (all synthetic texts, 20:31 UTC) shows no HTML, image, comment or decoded entity from commit text.
- 2026-12-22: T-14 review round 2 (all three subagents, fresh packet): no blocking findings. Two reviewers found that `*`, `_` and `~` between two bare URLs could still give italics or strikethrough on GitHub; confirmed with a fourth synthetic check. Stopped and asked; the human chose entities for these three as well. Other findings fixed: reading loop for files, terminal end of file, stronger purity check, seven test gaps.
- 2026-12-22, 20:38 UTC: fifth renderer check with the final escaping and all four fixture groups (119 synthetic texts, `mode: gfm`): all bold scopes intact; no HTML, comment, image, emphasis or strikethrough from commit text. Only the documented automatic links, checkboxes, maths and emoji appear.
- 2026-12-22: T-14 review round 3 (all three subagents, fresh packet): no blocking and no medium findings; reports stored as `docs/reports/M7-reviews/002-<agent>.md`. The low findings were fixed afterwards in tests, documents and one docstring; no behaviour changed, so no fourth round was run.
- 2026-12-22: T-15 done: final M7 report, `LATEST.md` and roadmap written; all gates and mutants repeated after the last fixes (1279 passed, 6 Linux-only tests skipped, on Python 3.12 and 3.13; 77 of 79 mutants caught). Protected files unchanged. H3 requested and approved the same day. NOT VERIFIED at that time: CI and Linux.
- 2026-12-22: Committed as `a7239ab`, pull request #10. CI run 51170732102 passed 6/6; the 6 Linux-only tests ran and passed on Python 3.12 and 3.13.
- 2026-12-22: Merged by the human as `05e32b4` after an independent review (H4). CI run 51190670606 on `main` passed 6/6.

## Approval

- Approved by Krystian Styczeń, 2026-12-22: "I approve H2, including decisions P-1 through P-4, with one correction identified during independent verification." The correction: forgetting `-z` does not always give an invalid message (see REQ-3 of the spec). The same message asks for regression tests of this ambiguity, no heuristic format detection and no change to Spec 001 behaviour.
