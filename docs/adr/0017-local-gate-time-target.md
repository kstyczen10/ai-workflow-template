# ADR-0017: Time target for the complete local gate

- Status: Accepted
- Date: 2026-12-25
- Related: NFR-07, M10, Spec 004 (REQ-14), ADR-0002

## Context

NFR-07 asked for a local full gate in less than 30 s. The number was set on 2026-12-20, before there were tests for hooks, subagents,
documents and the demo application. It was never met since these tests exist, and no document said which commands "full gate" means.

**The complete gate** is every command in the table "Commands" of [AGENTS.md](../../AGENTS.md), because all of them must pass before a
commit is proposed. That includes a second test run on Python 3.13. The container tests are not part of it: they need Docker and run in CI.

It was measured five times in a row on 2026-12-25: commit `208e64c`, clean clone, one command after another, no other work on
the computer, tools and packages already downloaded. Windows 11 laptop, Intel i7-12650H, 16 GB of memory, uv 0.14.0. Every command passed
in every run, with 1430 tests passed and 7 skipped on each Python version.

| Step | Run 1 | Run 2 | Run 3 | Run 4 | Run 5 |
|---|---|---|---|---|---|
| Tests with coverage, Python 3.12 | 95.2 s | 94.1 s | 95.7 s | 98.6 s | 95.7 s |
| Tests with coverage, Python 3.13 | 94.0 s | 95.9 s | 95.1 s | 97.5 s | 95.6 s |
| All pre-commit hooks | 7.0 s | 7.2 s | 7.0 s | 7.7 s | 7.0 s |
| Sync (twice), lint, format, coverage check, lockfile | 2.4 s | 1.6 s | 1.6 s | 1.6 s | 1.9 s |
| **Complete gate**, with the time between the steps | **199.5 s** | **199.8 s** | **200.3 s** | **206.4 s** | **201.2 s** |

The median is 200 s. The same laptop was slower at other times: one test run took 106 s earlier that day and 122 s on 2026-12-24.
With 122 s for each test run, the complete gate would take about 255 s. This value is calculated, not measured.

## Decision

1. The target for the local full gate becomes **less than 5 minutes**. The targets for hooks (2 s) and CI (5 minutes) stay.
2. "Local full gate" means the complete gate as defined above. No required check is left out to reach the target.
3. The target applies to one gate on an otherwise idle computer, after the first download of tools and packages.
4. Tests stay serial. No test, threshold, time limit or approval rule changes, and no dependency is added.
5. If a normal run takes longer than 5 minutes, the cause is examined first. Raising the target again needs a new decision.

Why 5 minutes: it leaves room above the slowest expected run (about 255 s). A target of 4 minutes would fit the five runs, but not the
slower days that were already seen. A target that fails without a change in the code teaches people to ignore it.

## Alternatives considered

- **Keep 30 s**: not reachable with the present tests. Even the tests of one Python version, spread over eight processes with coverage,
  took 28 to 35 s.
- **Define the gate as one Python version or as `pytest` alone**: gives a smaller number, but hides checks that are required.
- **Run tests in parallel with `pytest-xdist`**: needs two new development packages. An experiment without them, with the tests of one Python
  version started as eight processes, took 28, 30 and 35 s with coverage; `pytest-xdist` itself was not tried. Deferred to a future version.
- **Build the test repository of the review packet once per module**: these tests take about 38 s of a run, because every test creates its own
  repository. The gain was not measured. Deferred with the previous item.
- **4 minutes**: see above.

## Consequences

- The documented target agrees with what the gate does. It describes the present speed; **it does not make the gate faster**.
- Waiting 3 to 4 minutes before each commit is a real cost. For a quick answer, run a part of the tests; the complete gate stays required.
- Tests with their own time limit (2 s per hook, 0.5 s per analysis) can still fail when several gates run at the same time. Run one gate alone.
- The measurements come from one Windows laptop. Other computers, Linux and macOS were not measured locally.
- The assertion in `tests/test_adoption_docs.py` that repeats the target, and its negative controls, follow this decision.
- Accepted by Krystian Styczeń on 2026-12-25 ("I approve ADR-0017 and the new five-minute local full-gate target.").
- Corrected on 2026-12-25 after the independent review of pull request #13: the median is 200.3 s; the first version said 201 s. The table and
  the decision did not change.
