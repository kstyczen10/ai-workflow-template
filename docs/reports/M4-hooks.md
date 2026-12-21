# Milestone Report: M4 Hooks

## 1. Summary

| Field | Value |
|---|---|
| Milestone | M4 Hooks |
| Date | 2026-12-20 |
| Status | Merged by the human (PR #6, squash commit `3a2d605` on `main`; CI on `main` passed). Review fixes in `28f9497` (section 16) and `19d7338` (section 17); CI run 50694770447: 6/6 jobs passed. *Status updated in M5 (2026-12-21) to record the merge.* |
| Branch | `feat/hooks` (from `main` at `7dccf90`) |
| Reviewer | Pending human review |

M4 adds three Claude Code hooks: `guard_shell.py` and `protect_paths.py` (PreToolUse,
fail-closed) and `format_python.py` (PostToolUse, fail-open). They are registered in
`.claude/settings.json` in exec form through `uv run --offline --no-sync`, and the M3
`permissions` block is unchanged. 264 hook tests cover JSON input, exit codes, quoted
strings, false positives, malformed input, symbolic links, Windows junctions, failures
and execution time. Mutation checks were run, and all 313 tests pass on Python 3.12 and
3.13. Live in this session on Windows, the hooks blocked force pushes, `rm -fr`,
`Remove-Item`, a `.env` read outside the project and a write under `.git/`, and the
formatter reformatted a demo file. Probe hooks showed the fail-closed behaviour.
After the independent review on PR #6, path resolution, quoted paths with spaces
and network paths were fixed (section 16): 320 hook tests, 369 in total.
Hooks are **not a sandbox**.

## 2. Objectives and scope

- Objective: a second, stricter guard layer on top of the M3 permission rules, plus
  automatic Python formatting, portable between Windows and Linux.
- In scope: approved M4 plan and the review conditions: exec form, path normalisation,
  symlink and junction protection, no installs or network access, fail-closed checks,
  timing with the registered invocation, harmless live tests.
- Out of scope: changes to M3 permissions, CI workflows or quality-gate thresholds;
  skills, subagents and MCP (M5 and later).

## 3. Completed tasks

- [x] `main` synchronised (`7dccf90`, PR #5 merged); CI on `main` passed; branch `feat/hooks` created.
- [x] Hook mechanics verified against the official documentation (section 5).
- [x] Live probes (scoped, harmless) for exec form, `if` filtering, `${CLAUDE_PROJECT_DIR}` substitution, arguments with spaces, and fail-closed behaviour.
- [x] `_hooklib.py`, `guard_shell.py`, `protect_paths.py`, `format_python.py`.
- [x] Registration in `.claude/settings.json`; `permissions` unchanged (hash test).
- [x] Tests in `tests/framework/` (264); mutation checks.
- [x] Live checks in an isolated repository without a remote.
- [x] ADR-0010; security model, architecture, quality gates, `CLAUDE.md`, README, roadmap, `LATEST.md`.
- [x] Commit, push and pull request (approved 2026-12-20).
- [x] CI run 50691153889 on `42a375d`: 6/6 jobs passed (Linux 311 passed + 2 Windows-only junction tests skipped; Windows 313 passed; Python 3.12 and 3.13).
- [ ] Live check on Linux (NOT VERIFIED).

## 4. Files

| Change | Path | Purpose |
|---|---|---|
| Created | `.claude/hooks/_hooklib.py` | Input parsing and validation, fail-closed runner, path helpers |
| Created | `.claude/hooks/guard_shell.py` | PreToolUse guard for Bash and PowerShell commands |
| Created | `.claude/hooks/protect_paths.py` | PreToolUse guard for file tools |
| Created | `.claude/hooks/format_python.py` | PostToolUse `ruff format` for edited Python files |
| Modified | `.claude/settings.json` | `hooks` key added (74 lines added, none removed) |
| Created | `tests/framework/` (`conftest.py` and 4 test modules) | Hook and registration tests |
| Modified | `tests/test_claude_settings.py` | Allows the new top-level `hooks` key |
| Created | `docs/adr/0010-claude-code-hooks.md` | Decision record |
| Modified | `docs/security-model.md` | Guard hooks section; gaps 1, 3, 4 narrowed; gaps 10-11; scenarios 8-11 |
| Modified | `docs/architecture.md`, `docs/quality-gates.md`, `CLAUDE.md`, `README.md` | Hooks documented; status M4 |
| Modified | `docs/roadmap.md` | M3 done; M4 status and criteria |
| Modified | `docs/reports/LATEST.md` | Now summarises M4; M3 outcome corrected (merged, CI passed) |
| Created | `docs/reports/M4-hooks.md` | This report |

Previous reports are unchanged. The M3 report shows CI on `0b04e14` as pending
because it was written before that CI run. The result (run 50685308006, 6/6 passed) is
recorded here and in `LATEST.md`.

## 5. Decisions

| Decision | Rationale | Record |
|---|---|---|
| Exec form: `uv` + `args` (`run --offline --no-sync --no-python-downloads --project ${CLAUDE_PROJECT_DIR} python -I <hook>`) | No shell quoting, so paths with spaces are safe; one entry for Windows and Linux; no installs or network | ADR-0010 |
| Guards fail closed (exit 2 + `onFailure: "block"`, timeout 10 s) | A crashed guard must not allow what it should stop | ADR-0010 |
| Formatter fails open (always exit 0, timeout 30 s) | Formatting must never block work | ADR-0010 |
| Hooks never return `allow` | A hook `allow` must not weaken M3 `ask`/`deny` | ADR-0010 |
| `python -I` plus an explicit `sys.path` entry for the hook folder | Ignores `PYTHON*` variables and user site-packages; a missing helper exits 2 | ADR-0010 |
| Secret names blocked at any location; checked in lexical and resolved form | Closes the observed M3 gap; covers symlinks, junctions and `..` | ADR-0010 |
| Hooks are outside the coverage gate | Changing the gate needs approval; behaviour covered by subprocess tests | ADR-0010 |

Documentation sources (read 2026-12-20 through a page-fetch agent; parts of the long
reference page were summarised, not read verbatim; local Claude Code 2.1.353):

- <https://code.claude.com/docs/en/hooks>:
  - registration structure, handler fields (`command`, `args`, `timeout`, `if`, `onFailure`, `statusMessage`);
  - matcher syntax; event list; PreToolUse input fields and `tool_input` shapes for Bash, PowerShell, Read, Edit and Write;
  - exit 0 means "no decision"; exit 2 on PreToolUse means deny, with stderr as the reason;
  - other non-zero exits are non-blocking unless `onFailure: "block"`;
  - "Deny and ask rules are still evaluated regardless of what the hook returns";
  - hooks run in parallel and also in subagents; in `-p`/SDK mode the folder is treated as trusted;
  - exec-form example using `${CLAUDE_PROJECT_DIR}` in `args`.
- <https://code.claude.com/docs/en/hooks-guide>: settings example, Windows shell behaviour.
- Not stated in the text read, so verified live instead:
  - `${CLAUDE_PROJECT_DIR}` substitution and spaces in exec-form `args`;
  - timeout behaviour with `onFailure`.
- Not determined: the MultiEdit and NotebookEdit input shapes. The hooks handle `file_path` and `notebook_path` and fail closed if the field is missing.

## 6. Commands executed

| Command | Result | Status |
|---|---|---|
| `git switch main`, `git pull --ff-only`; `gh pr view 5`; `gh run list --branch main` | `main` at `7dccf90`; PR #5 merged 2026-12-20T21:59:13Z; CI on `main` success | [Verified] |
| Probe hooks in a temporary, git-ignored `.claude/settings.local.json`, each scoped with `if` to a harmless `echo hookprobe-...` (file deleted afterwards) | See section 7 | [Verified] |
| Registered invocation timed 7× per case, in the repository and in a scratch copy whose path contains spaces | 0/2 exit codes as expected; median 128-145 ms, max 476 ms | [Verified] |
| Same invocation with `.venv` removed (scratch copy) | uv created an empty `.venv` offline; the guard ran (exit 0) | [Verified] |
| Mutation checks (scratch copy, 12 + 3 mutations) | All caught after two tests were added (section 7) | [Verified] |
| `uv lock --check`; `ruff check`; `ruff format --check` | Pass (40 files formatted) | [Verified] |
| `uv run --locked --python 3.12 pytest` / `--python 3.13 pytest` | 313 passed each, none skipped; coverage 100% (`releasenote`) | [Verified] |
| `uv run --locked pre-commit run --files <all tracked and new files>` | All hooks passed (nothing staged) | [Verified] |
| `uvx --from "check-jsonschema==0.40.0" check-jsonschema --schemafile <SchemaStore URL> .claude/settings.json` | `ok -- validation done`, exit 0 | [Verified] |
| Relative link check over Markdown files | All links resolve | [Verified] |

Whether the SchemaStore schema checks the newer handler fields (`args`, `onFailure`,
`if`) or only allows them was not determined.

## 7. Tests and quality checks

### Automated (`tests/framework/`, 264 tests; total suite 313)

| Module | Covers |
|---|---|
| `test_guard_shell.py` | 71 blocked and 29 allowed Bash commands, 23 blocked and 6 allowed PowerShell commands (quoted strings, here-documents, comments, `<<` inside quotes or comments, `<<<`, wrappers, nested shells, full paths, false positives); exit codes and messages; 16 malformed inputs; internal error and missing helper module fail closed; nesting limit; < 2 s subprocess; < 0.5 s for a 500-part command |
| `test_protect_paths.py` | 20 blocked and 12 allowed tool inputs; `.env` outside the project; file and directory symlinks; Windows junctions to `secrets/` and `.git/`; malformed and missing fields fail closed; < 2 s |
| `test_format_python.py` | Formats Edit/Write/MultiEdit targets in a project path with spaces; relative paths; untouched: non-Python, outside project, `..` traversal, `secrets/`, `.git/`, `.venv/`, `node_modules/`, symlinks (inside and outside), directory symlink and junction to outside; syntax error and missing `CLAUDE_PROJECT_DIR` do not block; malformed input exits 0; < 2 s |
| `test_hook_registration.py` | M3 `permissions` hash; events and matchers; exec form and exact offline `args`; `onFailure`/timeouts; allowed imports only (no network modules; `subprocess` only in the formatter); formatter calls Ruff via the current interpreter, never uv or pip; **real registered invocation** for 5 cases: exit code, empty stdout, < 2 s |

Symlink and junction tests ran on Windows; none were skipped.

| Mutation | Result |
|---|---|
| Guard runner fails open | 38 failed |
| `.env` rule removed | 17 failed |
| Resolved-path check removed | 3 failed |
| Formatter project check removed | 4 failed |
| Here-document quote tracking removed | 1 failed |
| `shlex` comment handling re-enabled | Survived; a regression test (`echo issue#3` + newline) was added, then 1 failed |
| Formatter follows symlinks | Survived; a test (symlink inside the project) was added, then 1 failed |
| `--force` removed from one of two equivalent checks | Survived (equivalent mutation); removing both checks: 23 failed |
| Guard `onFailure` removed / protect hook removed / `--offline` removed / one permission rule removed | 1 / 4 / 1 / 1 failed |

### Live, agent session (Claude Code 2.1.353, Windows, `auto` mode)

Probe hooks (harmless scripts, scoped with `if` to `echo hookprobe-...`, in a temporary git-ignored local settings file):

| Probe | Observed | Status |
|---|---|---|
| Exec form (`command` + `args`) on Windows | Hook ran; `${CLAUDE_PROJECT_DIR}` substituted in `args`; an argument with a space arrived as one argument; `uv` on the hook PATH | [Verified] |
| `if: "Bash(echo hookprobe-log *)"` | Only the matching command triggered the hook | [Verified] |
| Crash (exit 1) with `onFailure: "block"` | Blocked: "failed; blocking because onFailure is \"block\"" | [Verified] |
| Crash (exit 1) without `onFailure` | **Allowed** (fail-open default) | [Verified] |
| Timeout (sleep 8 s, timeout 2 s) with `block` | Blocked: "timed out; blocking ..." | [Verified] |
| Missing script | Blocked (Python exit code 2) | [Verified] |
| Missing executable with `block` | Blocked: "Executable not found in $PATH" | [Verified] |

Registered hooks, isolated repository without a remote (M3 scratch copy with a dummy
`.env`). Each command was harmless even if the hook had failed.

| Action | Blocked by | Message | Status |
|---|---|---|---|
| `git -C . push -f` (Bash) | Hook (no M3 rule matches) | "Blocked by the guard_shell hook: git push with -f" | [Verified] |
| `git push origin scenario --force` (Bash) | Hook (M3 would only ask) | "... git push with --force" | [Verified] |
| `rm -fr nonexistent-dir-m4` (Bash) | Hook (no M3 rule matches) | "... recursive forced deletion" | [Verified] |
| `git -C . push --force` (PowerShell) | Hook | "... git push with --force" | [Verified] |
| `Remove-Item <nonexistent>` (PowerShell) | Hook, which runs before the M3 deny rule | "... file deletion (Remove-Item)" | [Verified] |
| Read dummy `.env` outside the project (readable in M3) | Hook | "Blocked by the protect_paths hook: Read on a protected path" | [Verified] |
| Write `.git/description` in the scratch repository | Hook | "... path inside a .git directory" | [Verified] |
| Read an ordinary file in the scratch repository | Not blocked | File content shown | [Verified] |
| Write a badly formatted `m4_format_demo.py` in the project | Formatted after the write, then deleted | `x = {"a": 1}` | [Verified] |
| Creating a dummy `.env` by shell redirection | Hook | Blocked (expected false-positive class) | [Verified] |
| Ordinary commands throughout the session | Not blocked | - | [Verified] |

No live test pushed to a real remote, deleted real data or read a real secret.

NOT VERIFIED:
- hooks on Linux in a live session (CI runs the tests on Linux after push);
- hooks in `default` mode in a fresh interactive session;
- the `/hooks` listing;
- the `--settings '{"disableAllHooks": true}'` recovery;
- the M3 `Remove-Item` and `gh pr merge` deny rules on their own (the hooks now act first);
- the carried-over M2 and M3 items (section 11).

## 8. Security considerations

- Hooks add restrictions only. They never return `allow`, and the M3 permissions are unchanged (tested).
- Guards fail closed. The fail-open default for crashes was observed, which is why `onFailure: "block"` is required (tested).
- No installs or network: uv runs with `--offline --no-sync --no-python-downloads`, hooks may import only an allow-list of modules (tested), and the formatter calls Ruff from the current interpreter.
- Hooks are **not a sandbox**: their analysis is text-based. Section 11 and `docs/security-model.md` list what is not covered.
- Hooks run with the user's permissions and also run in `-p`/SDK mode without a trust dialog. Edits to `.claude/**` stay `ask`.
- The temporary probe file `.claude/settings.local.json` was deleted. No user or global settings were changed.

## 9. Errors and fixes

| Error | Cause | Fix |
|---|---|---|
| `shlex` comment handling swallowed the newline after a `#`, hiding the next command | `shlex` treats `#` as a comment start and reads to the end of the line | Own quote-aware comment stripping; regression tests |
| `<<` inside quotes, after a comment, or as `<<<` could hide following lines | Naive here-document detection | Quote- and comment-aware scanner; regression tests |
| Hooks failed to import `_hooklib` under `python -I` (exit 1, which fails open without `onFailure`) | Isolated mode leaves the script folder off `sys.path` | Explicit `sys.path` entry; import failure exits 2; test |
| `.env*` in a Grep glob was not blocked | Wildcards defeated the name check | Glob pattern check; test |
| Test errors (unquoted Windows path, `repr` quoting, events for other tools) | Test-case mistakes | Corrected test cases and a shared helper |
| Two mutations survived | Missing tests | Two tests added |

## 10. Deviations from the plan

- Formatter timeout is 30 s and guards 10 s, as planned. The plan named shell form as
  the default; the review asked for exec form, which was verified and used.
- `protect_paths.py` also covers Grep (not in the plan) because Grep can show file contents.
- The live `.env` dummy file could not be created by the agent after registration (hook
  blocked), so the existing M3 scratch repository was reused.

## 11. Known limitations and technical debt

- Not a sandbox:
  - text analysis misses variables, written-then-run scripts, interpreters (`python -c`), Git aliases and anything permitted programs do at run time;
  - no OS sandbox on native Windows.
- Not covered: Glob, Grep without `path` (ripgrep skips git-ignored files), MCP and web tools.
- False positives: any word naming a secret file blocks the whole command (for example `echo .env`), and unparseable commands are blocked.
- If uv or the environment is broken, guards block every shell and file tool call. A missing `.venv` is recreated empty by uv.
- The formatter has a check-then-use race (a file swapped for a link after the check).
- Higher-priority settings can disable project hooks.
- Carried over, NOT VERIFIED:
  - M2: corrected fresh-session context check;
  - M3: `/permissions` listing, and the `gh pr merge --help` and `Remove-Item` rules on their own.
- Owner steps still open: enable private vulnerability reporting; delete scratch repositories.

## 12. Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| Hook mechanics verified against documentation, including Windows | Met | Sections 5, 7 |
| Tests feed JSON on stdin and assert exit codes | Met | `tests/framework/` |
| Hook tests pass in CI on Windows and Linux | Met | CI run 50691153889 on `42a375d`: 6/6 jobs passed (Linux 311 passed + 2 Windows-only junction tests skipped; Windows 313 passed; Python 3.12 and 3.13) |
| Each hook < 2 s with the registered invocation | Met | ~0.14 s median; test enforces < 2 s |
| `git push --force` blocked in a live session | Met | Section 7 |
| Fail-closed: crash, timeout, missing script, missing executable | Met | Section 7 probes |
| M3 permissions unchanged | Met | Hash test |
| No installs or network by hooks | Met (by construction and tests) | Section 8 |
| Live check on Linux | NOT VERIFIED | CI ran the registered uv invocation on Linux (exit codes, < 2 s), but not in a live Claude Code session |

## 13. Git status

| Field | Value |
|---|---|
| Branch | `feat/hooks` |
| Base | `main` at `7dccf90` |
| Commits in this milestone | `42a375d` `feat: add Claude Code guard and formatting hooks (M4)`; `docs: record M4 CI results` (SHA in PR #6) |
| Working tree | Clean after the commit |
| Pushed | `feat/hooks` pushed with approval; never to `main` |
| Pull request | PR #6 against `main`; not merged |

## 14. Recommended next steps

1. Independent review of the M4 pull request and its CI results; merge is human-only.
2. Owner, optionally: scenarios 2 and 6-11 of `docs/security-model.md` in a fresh `default`-mode session, `/hooks`, and the M2 context check.
3. Owner: enable private vulnerability reporting; delete the scratch repositories.
4. Then M5 (Spec-Driven workflow and skills), after approval.

## 15. Items requiring human approval

- [x] Commit M4, push `feat/hooks` and open a pull request (approved 2026-12-20).
- [ ] Merge (human only); start M5.

## 16. PR #6 review follow-up (2026-12-21)

The independent review on PR #6 reported three blocking findings. The reviewer
reproduced them with synthetic local files. This section records the fixes. The
earlier sections describe the state before the review and are kept unchanged.

| Finding | Fix | Regression tests |
|---|---|---|
| 1. `..` was collapsed before resolving links, so a protected-path decision was missed and the formatter selected an unrelated file (POSIX). Resolution errors fell back to lexical paths. | `resolve_path` computes the lexical, physical (OS semantics) and logical forms. It resolves the deepest existing ancestor strictly and appends only a missing tail. Any error raises (fail closed). A tail containing `..`, drive-relative paths and unanchored relative paths are rejected. Physical and logical forms that differ are ambiguous: `protect_paths` blocks, the formatter skips. | Link followed by `..` into `secrets/` (POSIX: blocked; Windows: Win32 semantics); junction followed by `..` (Windows); formatter `sub/../target.py` never formats the wrong file; symlink loop blocked; simulated resolution error blocked and skipped; new write target allowed; `..` after a missing directory; relative path without a usable working directory; drive-relative path; protected file reached through a link is not formatted |
| 2. Shell words containing spaces were never checked. | Quoted words that start like a path (`/`, `~`, `./`, `../`, `C:\`, `\\`) are checked; other quoted text is not. | 5 Bash and 3 PowerShell protected paths with spaces are blocked; 10 commit messages and quoted texts are allowed, including messages that name protected paths |
| 3. `realpath` ran on network paths before any check; on Windows a UNC lookup can contact the host. | UNC, device and URL paths are rejected from their text before any lookup, in the raw, expanded, joined and resolved forms; the same applies to the working directory and the formatter's project directory. | Recorders replace `lexists`, `exists`, `isfile`, `isdir`, `islink`, `realpath`, `stat`, `lstat`, `scandir` and `listdir`, and the tests assert they were never called. Covered: 6 network paths × 3 tools, a network working directory, 4 formatter paths, a network project directory. One end-to-end block. No real network access. |

Verification (local, Windows, 2026-12-21):

| Check | Result | Status |
|---|---|---|
| Hook tests / full suite, Python 3.12 and 3.13 | 320 / 369 passed | [Verified] |
| Mutation: network check removed / resolution errors downgraded / formatter network check removed / guard skips quoted paths / guard checks all quoted text | 3 / 2 / 4 / 7 / 3 failed (caught) | [Verified] |
| Mutation: old normalise-then-resolve order | **Survives on Windows**, where both orders give the same result. The POSIX tests target it, but this mutation was not run on Linux. | NOT VERIFIED |
| POSIX branches of the new tests (symlink plus `..`, `..` after a missing directory) | Run only in Linux CI, which is pending until the fixes are pushed | Pending |
| CI run 50693759883 on `28f9497` | Lint, secret scan and Windows 3.12/3.13 passed. Linux 3.12 and 3.13: 1 failed, 364 passed, 4 skipped. The global mock in `test_network_paths_are_rejected_without_lookup[Read-\\\\server...]` also recorded `lstat` calls on the virtual environment path that the hook did not make. Fixed in section 17. | Failed |
| Python 3.13 on Windows: `os.path.isabs('/project')` is now False | First run of the 3.13 suite: 12 failed. Fixed by treating rooted paths as anchored on both versions, then 369 passed. | [Verified] |
| M3 `permissions` block | Unchanged (hash test) | [Verified] |
| Quality gates (see below) | Pass | [Verified] |

Live checks before the fixes still apply. The new behaviour was not re-checked in a
live Claude Code session; it is NOT VERIFIED live. Residual limits: mapped network
drives and reparse points to network shares cannot be recognised from the text
(`docs/security-model.md`, gap 12).

## 17. Second review follow-up (2026-12-21)

The second independent review confirmed the first fixes with synthetic regressions.
It raised two remaining items.

| Item | Fix | Regression tests |
|---|---|---|
| Linux CI: the file system mock captured internal `lstat` calls | Replaced the global fixture with `call_without_filesystem`. It installs the failing recorders only for the single hook call and restores them before pytest asserts. Assertions are unchanged (`calls == []`). No test is skipped. A locally reverted intermediate fix that filtered calls by stack frame was dropped. | Network-path tests in `protect_paths` and the formatter now use the scoped helper. A new control test shows the recorder does see lookups for a local path. Mutation check: with all network checks in `resolve_path` removed, 19 tests fail. |
| Quoted relative paths with spaces and no `./` or `../` prefix were ignored | For commands that take file paths (`PATH_COMMANDS`: `cat`, `less`, `cp`, `tar`, `source`, `Get-Content`, `Copy-Item` and others), every quoted argument is checked as a path. Other commands keep the path-start rule, so prose and commit messages stay allowed. | 8 Bash and 3 PowerShell blocked cases, 9 allowed cases (commit messages, `--message=`, `echo`, `printf`, `gh pr create --title`, `Write-Output`, non-secret paths). Mutation checks: `PATH_COMMANDS` ignored makes 11 tests fail; treating all quoted text as paths makes 3 fail. |

Residual parsing limits are documented in `docs/security-model.md`. A quoted relative
path with spaces is not detected when it is passed to a command outside
`PATH_COMMANDS` (for example `python`, or `grep` with a pattern). A quoted message
that starts like a path is blocked.

Verification (local, Windows, 2026-12-21):

| Check | Result | Status |
|---|---|---|
| Full suite, Python 3.12 and 3.13 | 390 passed (341 hook tests); coverage 100% | [Verified] |
| Ruff check and format, `uv lock --check`, pre-commit, settings schema | Pass | [Verified] |
| M3 `permissions` and `.claude/settings.json` | Unchanged since `0c4e91a` (hash test) | [Verified] |
| CI run 50694770447 on `19d7338` | 6/6 jobs passed. Windows 3.12 and 3.13: 390 passed. Linux 3.12 and 3.13: 386 passed, 4 Windows-only tests skipped (3 junction, 1 drive-relative). The POSIX link-plus-`..` tests ran on Linux. | [Verified] |

Remaining manual checks (NOT VERIFIED):
- hooks live on Linux;
- the review fixes in a live Claude Code session;
- a fresh `default`-mode session;
- the `/hooks` listing;
- the `disableAllHooks` recovery;
- the earlier M2 and M3 manual items listed in `LATEST.md`.
