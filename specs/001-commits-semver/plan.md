# Plan 001: Conventional Commits parsing and Semantic Versioning

- Status: Implemented
- Feature: 001-commits-semver
- Spec: [spec.md](spec.md)

## Approach

Two pure modules under `src/releasenote/`, standard library only:

- `commits.py` parses one message (REQ-1–REQ-4, REQ-10–REQ-12) and analyses a list
  (REQ-5).
- `version.py` parses, formats and bumps SemVer versions (REQ-6, REQ-7, REQ-13).

Neither module performs I/O. Neither reads the clock, randomness or the
environment. Both return frozen dataclasses (REQ-8). The application decisions
are recorded in ADR-0013 (REQ-14).

Parsing a message, in order:

1. **Line endings (REQ-10).** Replace `\r\n`, then `\r`, with `\n`, so that line
   numbers in errors count logical lines whatever the line endings.
2. **Character check (REQ-12).** One pass over the code points. The first
   rejected one raises `CommitError("unsupported character U+XXXX at line L")`.
   Then strip leading and trailing blank lines. Split on `\n` only (never `str.splitlines`, which also
   splits on U+2028, U+0085 and others).
3. **Header (REQ-1, REQ-10).** A small scanner (amended after review round 1, so
   that a scope may contain `:`): find the first `:`; if a `(` comes before it and a
   `)` follows the `(`, take the first `:` after that `)` instead. The text before
   the separator is then checked in order: no whitespace before `:`, an optional
   `!`, a scope `type(scope)` (`([^()]*)\(([^()]*)\)`, not blank), then the type
   (`[A-Za-z][A-Za-z0-9-]*`). Only then the separator: exactly one space and a
   non-empty description. Each failed check raises its own reason (REQ-4), so the
   reason names the real fault. Every step is a single scan or an anchored
   `fullmatch` without nested quantifiers.
4. **Separator (REQ-11).** If there is a second line, it must be blank (spaces and
   tabs only). Otherwise raise `CommitError("missing blank line after the header")`.
5. **Body and footers (REQ-2, ADR-0013 item 7).** Scan the remaining lines once:
   - The footer section starts at the first line that follows a blank line and
     matches `^(BREAKING CHANGE|[A-Za-z0-9][A-Za-z0-9-]*)(: | #)(.*)$`. A line after a
     blank line, or anywhere inside the footer section, that starts with upper-case
     `BREAKING CHANGE:` or `BREAKING-CHANGE:` without the following space is rejected
     (REQ-3), so it is never read silently as body or continuation text.
   - Before it, the lines form the body. Trailing and leading blank lines are
     removed, and an empty body is `None`.
   - Inside it, a matching line starts a new footer. Any other line, including a
     blank one, is appended to the current value with `\n`. Trailing blank lines of
     a value are removed.
6. **Breaking (REQ-3).** `breaking = bang or any(footer.token in {"BREAKING CHANGE",
   "BREAKING-CHANGE"} and footer.separator == ": ")`. The comparison is
   case-sensitive. A breaking footer whose value is blank raises `CommitError`.
   `breaking_description` is the first such value, otherwise the description when
   `!` is present, otherwise `None`.

`analyze(messages)` calls `parse_commit` for each message, collects `CommitError`
reasons with their index, and computes the level as the maximum of the per-commit
levels (REQ-5).

Versions: `parse_version` first checks the length (at most 256 characters). It
then splits the text with `partition("+")`, `partition("-")` and `split(".")`, and
checks every part with `re.fullmatch` on ASCII classes (so a trailing newline is
rejected; `$` would accept it; `[0-9]`, never `\d`, which matches non-ASCII digits),
following the SemVer BNF. It checks each core number
against `MAX_COMPONENT` before calling `int()`: a number has 1–9 digits and no
leading zero. So no integer conversion of long digit strings ever happens (REQ-6,
REQ-13). `next_version` does the following:

- refuses an unknown level, and a directly built `Version` whose core numbers are
  not integers from 0 to `MAX_COMPONENT` (amended after review round 2);
- returns `None` for `NONE`, whatever the pre-release or build metadata (REQ-7);
- then refuses a pre-release or build base;
- then maps `MAJOR` to `MINOR` when the major version is `0`;
- then checks that the incremented part does not exceed `MAX_COMPONENT`.

Coverage (REQ-9, D10): pytest also writes `build/coverage.json`
(`--cov-report=json:build/coverage.json` in `addopts`). A new standard-library
script, `scripts/check_coverage.py`, validates the report before computing anything.
Missing, malformed or inconsistent data gives exit code 2:

- the file is missing, the JSON is invalid, or it is not an object;
- `meta.branch_coverage` is not true;
- a `totals` key is missing;
- a value is not a non-negative integer (booleans included);
- a covered count is above its total, or covered plus missing does not equal the
  total;
- a count is above 10^12 (`MAX_COUNT`);
- there are zero statements;
- `percent_covered` is not a number from 0 to 100, or does not match the counts.

It then reads `totals` and computes two figures, each failing below the threshold
(default 90, exit code 1):

- line coverage: `covered_lines / num_statements`;
- branch coverage: `covered_branches / num_branches`, where zero branches counts as
  100%.

CI runs it after pytest in every test job.

Reviews and reporting (REQ-15, REQ-16): after the gates pass, build the M6 review
packet and ask each subagent explicitly. Validate and sanitise the reports and
store them. After any substantive fix, rebuild the packet and repeat the affected
reviews; the reports from the final round are stored. Then write the Spec 001
progress report.

## Changes

| File | Change | Requirements |
|---|---|---|
| `src/releasenote/commits.py` | create: `Footer`, `Commit`, `CommitError`, `parse_commit`, `BumpLevel`, `Analysis`, `analyze` | REQ-1, REQ-2, REQ-3, REQ-4, REQ-5, REQ-8, REQ-10, REQ-11, REQ-12 |
| `src/releasenote/version.py` | create: `MAX_COMPONENT`, `MAX_LENGTH`, `Version`, `VersionError`, `parse_version`, `next_version` | REQ-6, REQ-7, REQ-8, REQ-13 |
| `tests/test_commits.py` | create: header, body, footers, breaking, separators, characters, analysis, robustness | REQ-1, REQ-2, REQ-3, REQ-4, REQ-5, REQ-10, REQ-11, REQ-12 |
| `tests/test_version.py` | create: grammar, round trip, limits, bumps | REQ-6, REQ-7, REQ-13 |
| `tests/test_purity.py` | create: AST import check, no dependencies, frozen results | REQ-8 |
| `scripts/check_coverage.py` | create: separate line and branch thresholds from the JSON report | REQ-9 |
| `tests/framework/test_check_coverage.py` | create: synthetic reports (pass, fail, missing, malformed) | REQ-9 |
| `pyproject.toml` | modify: add `--cov-report=json:build/coverage.json` to `addopts` (sensitive; approved under D10) | REQ-9 |
| `.github/workflows/ci.yml` | modify: add the step `Check line and branch coverage separately` after the pytest step (CI change; approved under D10) | REQ-9 |
| `AGENTS.md` | modify: command row for the coverage check; coverage rule says line and branch are each at least 90% (sensitive; approved under D10) | REQ-9 |
| `docs/quality-gates.md` | modify: coverage section and CI table | REQ-9 |
| `docs/adr/0013-releasenote-version-and-parsing-policy.md` | create (Accepted at H2, 2026-12-22) | REQ-14 |
| `docs/architecture.md` | modify: `releasenote` module layout and link to ADR-0013 | REQ-14 |
| `tests/framework/test_agents.py` | modify: validate the reports in `docs/reports/M7-reviews/` (valid, complete, sanitised) | REQ-15 |
| `docs/reports/M7-reviews/001-{code-reviewer,security-reviewer,qa-engineer}.md` | create: sanitised subagent reports | REQ-15 |
| `docs/reports/M7-spec001-progress.md` | create: Spec 001 progress report | REQ-16 |
| `docs/reports/LATEST.md`, `docs/roadmap.md` | modify: progress | REQ-16 |

Not changed: `.claude/` (settings, hooks, skills, agents, review script),
`.pre-commit-config.yaml`, `uv.lock`, and `dependencies = []`.

## Decisions

- ADR-0013 (`docs/adr/0013-releasenote-version-and-parsing-policy.md`, Accepted)
  records every [App] decision of the spec: M7 plan D2–D9 and the clarifications of
  2026-12-22. Accepted at H2, 2026-12-22.
- D10 (approved 2026-12-22): separate line and branch thresholds in CI through
  `scripts/check_coverage.py`. No ADR is needed; `docs/quality-gates.md` documents
  it.
- D11 (approved): review reports are stored in `docs/reports/M7-reviews/`, because
  spec directories allow only the three stage files.
- The public names stay in their modules. `releasenote/__init__.py` keeps only
  `__version__`; Spec 002 may add re-exports. No ADR is needed.
- No new dependency and no change to `uv.lock`.

## Test strategy

Every test names the acceptance criteria it covers (parameter IDs or docstrings).
The cases are listed per criterion.

| AC | Tests (file) | Cases |
|---|---|---|
| AC-1 | `test_commits.py::test_header_fields` | the five headers of AC-1; plus `Feat`, `FEAT` and `feat` all give `feat`; scope case kept; Unicode scope `(ü)` |
| AC-2 | `test_commits.py::test_spec_violations` | empty, blank, no colon, `feat:x`, `feat :x`, `feat: `, `feat:`, `feat(a: x`, `Merge branch 'main'`, `Revert "feat: x"`, `fixup! feat: x`; each reason names the rule |
| AC-3 | `test_commits.py::test_body_and_footers` | two-paragraph body; `Reviewed-by: Z`; `Refs #123`; header-only; footer directly after the header |
| AC-4 | `test_commits.py::test_multiline_footer_values`, `test_footer_like_body_paragraph_starts_footers` | continuation lines; blank lines inside a value; the next token ends the value; `Reviewed by: Z` is not a token; `Note: see below` starts the footers |
| AC-5 | `test_commits.py::test_breaking`, `test_other_spellings_are_not_breaking`, `test_empty_or_malformed_breaking_footer`, `test_lowercase_malformed_breaking_is_body`, `test_second_empty_breaking_footer_is_rejected`, `test_malformed_breaking_line_directly_after_body_text_is_body_text`, `test_hash_breaking_footer_does_not_give_the_description` | `feat!:`; `BREAKING CHANGE:`; `BREAKING-CHANGE:`; both together; two breaking footers; `breaking change:`, `Breaking-Change:`, `BREAKING CHANGE #y` not breaking; malformed lines after a blank line and inside the footer section; scope with `!` |
| AC-6 | `test_commits.py::test_analyze_levels` | the eight lists of AC-6; all permutations of `["fix: a", "feat: b", "chore!: c", "Merge x"]` give the same level |
| AC-7 | `test_version.py::test_valid_versions_round_trip` | the eleven strings of AC-7, plus the official SemVer precedence example list (all valid) |
| AC-8 | `test_version.py::test_invalid_versions` | the strings of AC-8; non-ASCII digits (`１.2.3`, Arabic-Indic digits) |
| AC-9 | `test_version.py::test_next_version` | the grid of AC-9; `NONE` from `1.2.0-rc.1` and `1.2.0+build.5` is `None`; a table for every combination of major 0 or 1, minor 0 or 5, patch 0 or 7, and each level |
| AC-10 | `test_commits.py::test_robustness`, `test_version.py::test_robustness` | 100 000-character description and body; 50 000 colons; 10 000 `(`, `)` and `!`; 5 000 footers; each REQ-12 code point; versions of 10 000 characters, 5 000-digit components and runs of dots; `isinstance(exc, (CommitError, VersionError))` only; no timing assertions |
| AC-11 | `test_purity.py` | AST import allowlist for `commits.py` and `version.py` (for example `dataclasses`, `enum`, `re`, `collections.abc`, `typing`, `__future__`); denylist `os`, `sys`, `io`, `pathlib`, `subprocess`, `socket`, `urllib`, `http`, `random`, `time`, `datetime`, `secrets`; `pyproject.toml` `dependencies == []`; assigning to each result type raises `FrozenInstanceError` |
| AC-12 | `tests/framework/test_check_coverage.py` | synthetic `totals`: line 95 with branch 85 fails; line 85 with branch 95 fails; 90 with 90 passes; zero branches passes; missing file, invalid JSON and missing keys fail with exit 2; prints both figures; a fixture of a real coverage.py 7.18 format-3 report passes (`test_coverage_py_format_is_accepted`); every malformed case asserts its reason; non-UTF-8, NaN/Infinity, oversized counts, out-of-range and inclusive thresholds, the percent tolerance, and the CLI flags and output streams are tested |
| AC-13 | `test_commits.py::test_header_restrictions` | `feat:  x`, `feat:\tx`, `feat(): x`, `feat(a(b)): x`, `feat( ): x`, `1feat: x`, `fe at: x`, `feat_x: x`, `fëat: x`; surrounding blank lines accepted; mixed line endings give the same `Commit` |
| AC-14 | `test_commits.py::test_missing_blank_line_after_header_is_rejected`, `test_blank_separators_are_accepted`, `test_footer_like_line_without_blank_line_stays_in_body` | missing blank line rejected; whitespace-only separator line accepted; three blank lines accepted; a footer-like line without a blank line before it stays in the body |
| AC-15 | `test_commits.py::test_rejected_characters`, `test_every_rejected_code_point_is_named`, `test_every_other_code_point_is_accepted_by_the_character_check`, `test_rejected_character_line_number_with_cr`, `test_neighbouring_characters_are_accepted` | the eleven code points of AC-15, each in the header, body and footer, with the error naming `U+XXXX`; tab in the body and emoji in the description accepted |
| AC-16 | `test_version.py::test_parse_limits`, `test_length_limit_boundary`, `test_increment_limits`, `test_max_component_is_all_nines`, `test_largest_components_parse`, `test_increment_up_to_the_limit_is_allowed`, `test_directly_built_out_of_range_version_is_refused`, `test_directly_built_max_version_is_accepted` | `999999999.999999999.999999999` parses; `1000000000.0.0`, `0.1000000000.0`, a 5000-digit component and 257 characters rejected; overflow for `MAJOR`, `MINOR` and `PATCH`, and `MAJOR` on `0.999999999.0` |
| AC-17 | review at H2; `test_spec_templates.py` (ADR format) | ADR-0013 accepted; linked from the spec, the plan and `docs/architecture.md` (link check) |
| AC-18 | `tests/framework/test_agents.py::test_m7_review_reports` | each of the three reports: `validate(report, packet)` (the manifest summary is stored with the report), `Coverage: complete`, `unsanitized == []` |
| AC-19 | link check; manual review | the progress report exists, follows the template, and `LATEST.md` links it |

Other checks:

- **Mutations**, as in M5 and M6, on a temporary copy:
  - bump rules: `fix` gives MINOR; breaking ignored; `0.y.z` gives MAJOR; `NONE`
    from a pre-release raises;
  - breaking detection: case-insensitive comparison; ` #` accepted;
  - footer start;
  - the separator check;
  - each rejected character range;
  - `[0-9]` replaced by `\d`;
  - the limit off by one;
  - the length check removed;
  - the line or branch threshold in `check_coverage.py` ignored.
- **Gates**: the `AGENTS.md` commands on Python 3.12 and 3.13, plus the coverage
  check; pre-commit; the settings schema; links.
- **CI**: six jobs, with the new step in each test job.

## Risks and rollback

- Strict parsing rejects messages that other tools accept. Mitigation: `analyze`
  reports each one with a reason, and ADR-0013 documents the choice.
- The footer start rule (ADR-0013 item 7) can misread a body paragraph that starts
  like `Word: text`. This is documented and tested.
- The JSON report path is written on every local pytest run, under the gitignored
  `build/`. A partial run (`pytest -k`) writes a partial report. The check is meant
  for the full run, as in CI.
- The CI change could fail on one platform. It uses only `uv run --locked python
  -I`, as the other steps do.
- Rollback: revert the Spec 001 pull request. No data, settings or dependencies
  change.

## Approval

- Status set to `Implemented` on 2026-12-25 with the owner's permission (M10 plan, Q-7). The content did not change.
- Approved by Krystian Styczeń, 2026-12-22: "I approve H2, the Spec 001 implementation plan and ADR-0013." Clarifications in the same message: full-string matching for version validation, including rejection of trailing newlines; the coverage checker rejects malformed, inconsistent or missing coverage data; empty breaking-change descriptions and malformed footer tokens clarified and tested; review packet rebuilt and relevant reviews repeated after substantive fixes.
