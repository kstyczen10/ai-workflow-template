# Latest Milestone: M9 Optional MCP and Adoption Guide

- Date: 2026-12-25
- Status: **pull request [#12](https://github.com/kstyczen10/ai-workflow-template/pull/12) open; the two findings of its independent review are fixed, awaiting H4.** Not merged. Branch `docs/adoption-guide`, base `main` at `3c4098b`.
- Report: [M9-adoption-guide.md](M9-adoption-guide.md); reviews in [M9-reviews/](M9-reviews/); [Spec 004](../../specs/004-adoption-guide/spec.md); [ADR-0016](../adr/0016-optional-mcp-policy.md).
- Previous: [M8-docker.md](M8-docker.md) (merged, PR #11, `3c4098b`).

## Outcome

- [customization.md](../customization.md) explains in nine steps how to adapt the template; `CONTRIBUTING.md` and a new README with a three-command quick start.
- [mcp.md](../mcp.md) and `.mcp.example.json`: MCP is optional and off. One new `ask` rule, `Edit(.mcp.json)`; everything else in the permission policy is unchanged.
- [verification.md](../verification.md) lists the 14 manual scenarios for M10.

## Verified

- All local gates on Windows with Python 3.12 and 3.13; coverage 100%.
- CI run [51567156410](https://github.com/kstyczen10/ai-workflow-template/actions/runs/51567156410) at `cf6b4b0`: 7 of 7 required jobs passed, with Linux and container tests; also at `0181d93`.
- The corrected guide was followed in five scratch copies up to its commit in step 7: demo replaced or renamed, Docker dropped or kept (image not built), history kept or deleted. Tests with a time limit failed in some parallel runs; the same tests passed in a later run of each copy.
- Quick start with an empty cache: the published revision without M9, and a local snapshot with M9.
- No MCP server is configured or was contacted.

## NOT VERIFIED

- CI for the review fixes: pending when this was written; the result is linked in the pull request.
- Guide: step 8 (GitHub settings), the image of a renamed project, and "replace the demo, keep Docker".
- A connection to the example server; the published revision with M9; adoption by a second person.
- V-1 to V-14: all `NOT RUN`.

## Open

1. H4: review and merge of pull request #12, once CI for the review fixes has passed (human only).
2. NFR-07: the local gate takes about 2 minutes instead of 30 s. Decision in M10.
3. Owner, after the merge: enable "Template repository" on GitHub. Delete the scratch folders of earlier live tests.

Do not start M10 before it is approved.
