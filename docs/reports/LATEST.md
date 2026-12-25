# Latest Milestone: M10 Release v1.0.0 (in progress)

- Date: 2026-12-25
- Status: **in progress.** Plan approved; pull request A [#13](https://github.com/kstyczen10/ai-workflow-template/pull/13) merged as `571ef39`; release preparation (B) on branch `chore/release-preparation`. Nothing is tagged or released.
- Report: [M10-release.md](M10-release.md) (progress report).
- Previous: [M9-adoption-guide.md](M9-adoption-guide.md) (merged, PR #12, `208e64c`).

## Outcome so far

- [ADR-0017](../adr/0017-local-gate-time-target.md): the target for the complete local gate is below 5 minutes; measured median 200 s. Faster tests are deferred to a future version.
- [releasing.md](../releasing.md): the release procedure. The tag points to the exact reviewed release commit, even if `main` advances.
- `CHANGELOG.md` exists without a release section; the adoption guide covers it.
- Two new `ask` rules for `gh release *`; all earlier permission rules are unchanged.
- Specs 001 to 004 are `Implemented`; status texts, `noqa` reasons and old `[VERIFY]` items are corrected.

## Verified

- All local gates on Windows with Python 3.12 and 3.13; coverage 100%.
- CI on `main` at `571ef39`, run [51712427426](https://github.com/kstyczen10/ai-workflow-template/actions/runs/51712427426): 7 of 7 jobs passed.
- Version change, changelog and package build, rehearsed in a scratch clone.
- The changed adoption guide, rehearsed on two paths up to its commit (demo replaced or renamed, both without Docker).

## NOT VERIFIED

- CI for the release preparation; its result is linked in the pull request.
- V-1 to V-14 in [verification.md](../verification.md): all `NOT RUN`.
- The commands for tag, draft and release; the new prompts in a live session.
- From M9: a connection to the example MCP server, step 8 of the guide, the image of a renamed project, "replace the demo, keep Docker", and adoption by a second person.

## Open

1. Review and merge of pull request B (human only).
2. The manual scenarios. Each `ACCEPTED LIMIT` needs the owner's individual approval and a reason; V-13 (independent adoption) is done before the release.
3. Pull request C: scenario results, version 1.0.0, changelog, README and SECURITY.md. Then tag, draft, publishing by the owner, and the record (D).

Every commit, push, pull request, tag and release needs its own approval.
