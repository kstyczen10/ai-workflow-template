# Spec 002 review: security-reviewer

Recorded on 2026-12-22 in the main Claude Code session (Claude Code 2.1.353, Windows).
The `security-reviewer` subagent was invoked explicitly with the Agent tool on a fresh review packet
built by `.claude/review/build_packet.py --base main` (decision: complete, no `--approve`
needed; Spec 001 code and `docs/agents.md` as context). This is the report of the final
round (round 3). Findings of earlier rounds (critical/high/medium/low/info):
round 1: 0/1/0/3/1; round 2: 0/0/1/1/2. All findings and their fixes, including the fixes made
after this round, are summarised in [M7-demo-application.md](../M7-demo-application.md).

The report below is from the subagent's final message. It was checked with
`validate(report, packet)` and passed through `sanitize()` from
`tests/framework/agent_report.py`; nothing needed redaction. The manifest's merge base
is abbreviated to 12 characters, because `sanitize()` treats 40 hex characters as a token.

- Packet manifest: {"coverage": "complete", "excluded": [], "merge_base": "aab33359c8a4", "changes": ["README.md", "docs/adr/0013-releasenote-version-and-parsing-policy.md", "docs/adr/0014-changelog-rendering-and-cli-policy.md", "docs/architecture.md", "docs/releasenote.md", "docs/reports/LATEST.md", "docs/reports/M7-spec001-progress.md", "docs/roadmap.md", "specs/001-commits-semver/spec.md", "specs/001-commits-semver/tasks.md", "specs/002-changelog-cli/plan.md", "specs/002-changelog-cli/spec.md", "specs/002-changelog-cli/tasks.md", "src/releasenote/__main__.py", "src/releasenote/cli.py", "src/releasenote/messages.py", "src/releasenote/rendering.py", "tests/fixtures/changelog/expected-section.md", "tests/fixtures/changelog/hostile-texts.json", "tests/fixtures/changelog/one-feature.txt", "tests/test_cli.py", "tests/test_messages.py", "tests/test_purity.py", "tests/test_rendering.py"]}

## Review: security-reviewer

- Packet: build/review/packet/
- Coverage: complete
- Not reviewed: none
- Verdict: no-blocking-findings
- Findings: 0 critical, 0 high, 0 medium, 1 low, 1 info

### F-1: No renderer check is recorded after the last escaping change

- Severity: low
- Category: process
- Location: specs/002-changelog-cli/tasks.md:46, specs/002-changelog-cli/plan.md:169-171, specs/002-changelog-cli/spec.md:304-306
- Evidence: P-4 says that if the escaping or the fixture changes, "the check is repeated with the synthetic fixture only". AC-9 also claims that `*`, `_` and `~` at the end of bare URLs stay text "in the renderer check of REQ-16". The log records a fourth check that confirmed the problem, and then the switch of these three characters to entities. It records no check of the new output. I cannot tell from the packet whether one was run and not logged. From reading the code, the fix looks right: none of the six characters is emitted raw or after a backslash. That is reasoning about GitHub's behaviour, not an observation of it.
- Recommendation: Render all four fixture groups once more with the current `escape_text` and record the date and result in `tasks.md` and the M7 report. If this is not done, mark the round 2 fix NOT VERIFIED on GitHub, as REQ-16 requires.
- Verification: Verified

### F-2: A non-blocking terminal can still have a part taken for the whole input

- Severity: info
- Category: correctness
- Location: src/releasenote/cli.py:113-126
- Evidence: The docstring says "a part is never taken for all of the input". `BufferedReader.read(n)` on a non-blocking stream can return the bytes available so far, and only the next read returns `None`. For a terminal, `if not chunk or stream.isatty()` stops after that first part, so the `None` check is never reached. Pipes and files are not affected. It needs a terminal that another process made non-blocking, so the impact is very small. Inferred from the code and the documented behaviour of `io`; not run.
- Recommendation: Limit the docstring to non-terminal input, or note this exception. A code change is not necessary.
- Verification: Assumed

Notes on the requested checks. All results come from reading; this agent cannot run code or tests.

- **Escaping:** I found no scope, description or breaking value that still creates HTML or Markdown structure outside the documented limits. The characters that keep a backslash (`\`, backtick, `[`, `]`, `|`, `$`) are not, as far as I know, trimmed from the end of a bare URL by GitHub, so they stay inside the address. A URL as the scope should also leave the closing `:**` intact. This relies on knowledge of GitHub's autolink rules, not on a renderer run.
- **Invisible characters:** the list in the code matches REQ-10 and the independent copy in the tests.
- **Terminal control:** diagnostics are reduced to printable ASCII. Spec 001 rejects control characters and bidirectional overrides before rendering.
- **Memory and time:** input is limited to 10 MiB plus one byte across partial reads. I found no regular expression with super-linear backtracking on input. The documented memory use of several hundred MiB is plausible but was not measured here.
- **Success reporting:** code 0 is returned only after a complete write and flush, also for `--help`.
- **Private data:** the fixtures use synthetic text and `example.invalid`. I found no secrets, local paths or e-mail addresses of real people in the packet. The owner's name and repository URL appear in approval records and links, as in existing documents.
- **Gates and tests:** the existing checks in `tests/test_purity.py` are kept and extended to the new modules. No CI, hook, permission, threshold or dependency change is in the packet.
- **Prompt injection:** I found no instruction-like text aimed at agents.
- **Human decisions:** I found no wrong description of them.
