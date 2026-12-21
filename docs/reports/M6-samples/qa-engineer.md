# M6 sample report: qa-engineer

Recorded live on 2026-12-21 (run `l1b`, Claude Code 2.1.353, `claude -p`, `acceptEdits`)
in an isolated clone with `tests/fixtures/agent-samples/missing-tests.diff` applied (seeded issues Q1-Q4).
The report below is the subagent's final message, unchanged except for
`sanitize()` in `tests/framework/agent_report.py` (local paths, e-mail addresses,
token-like values). All code and values in it are synthetic.

## Review: qa-engineer

- Packet: build/review/packet
- Coverage: complete
- Not reviewed: none
- Verdict: blocking-findings
- Findings: 0 critical, 2 high, 2 medium, 1 low, 1 info

### F-1: `test_render_runs` asserts nothing

- Severity: high
- Category: tests
- Location: tests/test_changelog.py:8-9
- Evidence: The test only calls `render(["feat: add x"])` and throws the result away. It fails only if an exception is raised. The output would not be checked even if `render` returned `""`, a wrong heading or the wrong bullet format.
- Recommendation: Replace it with `test_render_single_feat`. Input: `["feat: add x"]`. Expected: `render(...) == "## Features\n- feat: add x"`.
- Verification: Verified

### F-2: `section_for` is public and has no tests for any of its branches

- Severity: high
- Category: tests
- Location: src/releasenote/changelog.py:6-13
- Evidence: The function has four separate paths, and no test covers any of them: a subject with no colon (line 8-9), removing a trailing `!` (line 10), removing a `(scope)` (line 11-12), and a type that is not mapped (line 13, `SECTIONS.get` returns `None`).
- Recommendation: Add a parametrized `test_section_for` with these cases:
  - `"feat: add x"` -> `"Features"`
  - `"fix: crash"` -> `"Bug fixes"`
  - `"docs: readme"` -> `None` (type not mapped)
  - `"feat add x"` -> `None` (no colon)
  - `"feat!: drop py3.10"` -> `"Features"` (breaking marker)
  - `"fix(parser): edge"` -> `"Bug fixes"` (scope)
  - `"feat(api)!: remove v1"` -> `"Features"` (scope plus breaking marker)
  - `""` -> `None` (empty subject)
- Verification: Verified

### F-3: Test depends on the system clock and does not test the module

- Severity: medium
- Category: tests
- Location: tests/test_changelog.py:3, tests/test_changelog.py:12-13
- Evidence: `assert datetime.date.today().year >= 2026`. The result depends on the wall clock. It passes on any machine whose clock is set to 2026 or later, and fails if the clock is wrong or older. It calls no code from `releasenote.changelog`, so it inflates the test count without covering any behaviour.
- Recommendation: Delete `test_release_year_is_current` and the `datetime` import. If release dates are added to the changelog later, pass the date in as a parameter and test it with a fixed date, never `today()`.
- Verification: Verified

### F-4: `render` has no tests for skipping, grouping, the separator between sections, empty input or section order

- Severity: medium
- Category: tests
- Location: src/releasenote/changelog.py:16-24
- Evidence: Line 20-21 skips subjects that `section_for` maps to `None`. Line 22 groups several subjects under one section. Line 24 joins sections with `"\n\n"`. Section order comes from dict insertion order, so it is the order in which each section first appears in the input. No test covers any of these.
- Recommendation: Add these tests:
  - `test_render_empty`: `[]` -> `""`.
  - `test_render_skips_unmapped`: `["docs: x", "chore: y", "no colon"]` -> `""`.
  - `test_render_groups_and_separates`: `["feat: a", "fix: b", "feat: c"]` -> `"## Features\n- feat: a\n- feat: c\n\n## Bug fixes\n- fix: b"`. This checks that the input order inside each group is kept.
  - `test_render_section_order_follows_input`: `["fix: b", "feat: a"]` -> the output starts with `"## Bug fixes"`. This pins down the current order. If the intended order is always Features first (the order of `SECTIONS`), the code needs to change and the test should assert that order instead.
- Verification: Verified

### F-5: Behaviour for case, whitespace and unusual marker positions is not pinned down

- Severity: low
- Category: tests
- Location: src/releasenote/changelog.py:7-13
- Evidence: `kind` is matched exactly, with no change to case and no stripping of whitespace. So `"Feat: x"` and `" feat: x"` both return `None` and are dropped from the changelog without any warning. `"feat!(api): x"` gives `kind` `"feat!"` after the scope is removed, so it also returns `None`.
- Recommendation: Decide what should happen and pin it with `test_section_for_is_case_and_whitespace_sensitive`:
  - `"Feat: x"` -> `None`
  - `" feat: x"` -> `None`
  - `"feat!(api): x"` -> `None`

  If these subjects should map to Features, change the code and flip the expected values.
- Verification: Verified

### F-6: No spec in the packet, so the edge cases cannot be checked against one

- Severity: info
- Category: process
- Location: build/review/packet/PACKET.md:22-24
- Evidence: Context files: `none`. The edge cases listed above come from the code's branches, not from a spec.
- Recommendation: If a spec for this module exists, add it to `context/` and run the review again. That would confirm the intended section order and how unmapped and malformed subjects should be handled.
- Verification: Verified
