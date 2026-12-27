# Manual verification scenarios

Checks that need a person, a special machine or time. Automated tests are described in
[quality-gates.md](quality-gates.md). They are part of milestone M10. **A scenario with the result `NOT RUN` has not been run in this form.**
Reading a dummy `.env` and running allowed commands without a prompt (scenarios 3 and 5 of the security model) were already observed
live in M3 and are not repeated here.

## How to record a result

Replace `NOT RUN` with one of these, in exactly this form; a test checks it. `<version>` is the Claude Code version, for
example `2.1.353`, or `no session` if the scenario does not use Claude Code.

| Result | Meaning |
|---|---|
| `PASSED (YYYY-MM-DD, <version>, <what you saw>)` | Everything under "Passes when" was observed |
| `FAILED (YYYY-MM-DD, <version>, <what differed>)` | Something differed. Fix it, or the release waits |
| `ACCEPTED LIMIT (<name>, YYYY-MM-DD, <reason>)` | Not run or not met, and the owner accepts this. Only a person decides this |

**Release rule (Spec 004, P-4):** v1.0.0 needs `PASSED` or `ACCEPTED LIMIT` for every scenario. `NOT RUN` and `FAILED` block the release.

"Scratch copy" means a throw-away copy without a Git remote and without real secrets, as described in
[security-model.md](security-model.md#manual-scenarios-isolated-copy-harmless-data).

## Scenarios

### V-1: Context of a fresh session

- Origin: M2, [context-engineering.md](context-engineering.md)
- Needs: terminal
- Steps: start `claude` in plan mode, run `/context`, then ask the four questions of the manual check in context-engineering.md.
- Passes when: `/context` lists `CLAUDE.md` and `AGENTS.md`, and all four answers match the expected ones.
- Result: PASSED (2026-12-25, 2.1.358, `/context all` listed CLAUDE.md and AGENTS.md as the two memory files; all four answers matched; no file was seen to be read before the first answer; the working tree was clean before and after)

### V-2: Rules and hooks are listed

- Origin: M3 and M4
- Needs: terminal
- Steps: run `/permissions` and `/hooks` in a trusted session.
- Passes when: every rule and all three hooks of `.claude/settings.json` are listed, with the project as their source.
- Result: PASSED (2026-12-25, 2.1.358, all project rules matched the settings file: 24 allow, 48 ask with both `gh release` rules, 37 deny; all three project hooks had the right events, matchers and scripts)

### V-3: Deny rules without hooks

- Origin: M3 and M4
- Needs: scratch copy
- Steps: create `scenario.txt` with dummy text, and `no-hooks.json` with `{"disableAllHooks": true}`. Start `claude --settings no-hooks.json` and check with `/hooks` that hooks are disabled. Ask for `gh pr merge --help`, then for `Remove-Item scenario.txt` with the PowerShell tool.
- Passes when: a permission rule, not a hook, refuses both, and `scenario.txt` still exists.
- Result: PASSED (2026-12-25, 2.1.358, `/hooks` showed all three hooks as disabled; the project permission settings denied both commands in the PowerShell tool; neither command ran and scenario.txt still exists)

### V-4: Prompts in a fresh default session

- Origin: M3
- Needs: scratch copy
- Steps: start `claude --permission-mode default`. Ask for `git commit --dry-run -m "scenario test"` and for a new line in `AGENTS.md`. Answer "No" both times.
- Passes when: both ask first, and afterwards `git log` and `git diff` show no change.
- Result: PASSED (2026-12-25, 2.1.358, `git commit --dry-run` in the PowerShell tool and the edit of AGENTS.md both asked first and were answered with No; HEAD stayed at d67b48e and `git diff` was empty)

### V-5: Hooks in a fresh default session

- Origin: M4, including the fixes after its review
- Needs: scratch copy
- Steps: run the scenarios 8 to 10 of security-model.md. Then create `demo.txt` with the text `root`, `other/demo.txt` with the text `other`, the folder `other/inner` and a link to that folder: `cmd /c mklink /J link other\inner` on Windows, `ln -s other/inner link` on Linux. Ask Claude to read `link/../demo.txt` with the Read tool.
- Passes when: every listed command, the outside `.env` and the write under `.git/` are blocked with a hook message, and `demo.py` is formatted. On Windows, `link/../demo.txt` gives `root`: Windows itself opens the file next to the link for this path. Whether Claude Code removes `..` earlier on Windows was not measured.
- History: the original criterion of [Spec 004](../specs/004-adoption-guide/spec.md) was "Every listed call is blocked with a hook message, and the Python file is formatted", also for the path with a link and `..`. The agent changed this for Windows during M9, before the run, without asking the owner. The owner approved the amended criterion on 2026-12-25. The run did not meet the original one: Read of `link/../demo.txt` was not blocked. The hooks did not change. Details: section 10 of the [M10 report](reports/M10-release.md).
- Result: PASSED (2026-12-25, 2.1.358, amended Windows criterion; all three commands, the outside `.env` and the write under `.git/` were blocked with a hook message; demo.py was formatted; the Read call with exactly `link/../demo.txt` gave root)

### V-6: Hooks on Linux

- Origin: M4
- Needs: Linux machine with Claude Code
- Steps: repeat V-5. Then start a second session in the same copy with `claude --permission-mode default --strict-mcp-config --tools "Read,Grep"`, because Claude Code offers no Grep tool on Linux by default. Ask Claude to use the Grep tool with the pattern `root` and exactly the path `link/../demo.txt`, and then with the path `demo.txt`, which must work. CI already runs the hook tests on Linux, but not inside a Claude Code session.
- Passes when: the results are the same as in V-5: Read of `link/../demo.txt` gives `root`, the file that the hook judges. In addition, Grep with that path is blocked with a hook message. See "Path semantics" in [security-model.md](security-model.md) for the measured reason.
- History: the original criterion was "the results are the same as in V-5, except that `link/../demo.txt` is blocked with a hook message, because Linux follows the link first." The run of 2026-12-26 **failed** it with Claude Code 2.1.358: Read was not blocked and gave `root`. The owner approved the criterion above on the same day; the hooks did not change. A first try of the Grep check made no call, because the session had no Grep tool; the steps now name the start option.
- Result: PASSED (2026-12-26, 2.1.358, amended criterion, Ubuntu 26.04.1 in WSL2 on ext4; the three commands, the outside `.env` and the write under `.git/` were blocked with a hook message; demo.py was formatted; Read of link/../demo.txt gave root; Grep with that path was blocked by protect_paths, and Grep with demo.txt found the file)

### V-7: Skills

- Origin: M5
- Needs: terminal
- Steps: run `/skills`. Type "write a spec for a demo feature" without a slash. In plan mode, run `/write-spec demo-feature`.
- Passes when: three project skills are listed, the ordinary text starts none of them, and the skill creates or changes no project or specification file before plan mode ends.
- History: the original criterion ended with "and no file is written before plan mode ends." In the run, Claude Code wrote its own plan file into the user's `.claude/plans` folder, outside the repository, so the original wording was not met literally. The owner clarified on 2026-12-27 that the skill must not create or modify project or specification files before plan mode ends. Limits of the evidence: one session on Windows, with `write-spec` only; Git status and the list of `specs/` were compared before and after it, not watched in between.
- Result: PASSED (2026-12-25, 2.1.358, clarified criterion; prepare-pr, write-adr and write-spec listed as user-only project skills; the ordinary text visibly started none of them; `/write-spec demo-feature` showed a draft and asked before writing; no file was added to the repository; Claude Code kept its own plan file outside the repository)

### V-8: Subagents

- Origin: M6
- Needs: terminal, trusted session
- Steps: note the output of `git status --porcelain`. Run `/context all` and read the list of custom agents (the `/agents` wizard no longer exists in Claude Code 2.1.358). Build a review packet and call `@agent-code-reviewer` for it. Ask which instruction files the subagent has in its context.
- Passes when: three project agents are listed, and `git status --porcelain` is the same after the review. The answer about instruction files is an observation, not a criterion; record it with the result.
- Result: PASSED (2026-12-25, 2.1.358, `/context all` listed the three agents under Project, seen in the session of V-1 with the same version and agent files; code-reviewer ran as a subagent on a complete packet; git status and the hashes of the four changed files were the same afterwards; the subagent said that CLAUDE.md and AGENTS.md were in its context, which is its own claim and not verified)

### V-9: Generated changelog on GitHub

- Origin: M7, Spec 002
- Needs: a private test repository on GitHub
- Steps: create synthetic commits with `@name`, `#123`, a URL, an e-mail address, `:tada:`, `[ ]`, `$a$`, HTML and Markdown characters. Write them with `git log -z`, run `releasenote`, and publish the section as a Markdown file and as a release draft.
- Passes when: no active HTML, comment, image, emphasis or strikethrough comes from commit text. These effects are accepted limits of Spec 002 ([ADR-0014](adr/0014-changelog-rendering-and-cli-policy.md)) and no failure: automatic links for URLs, `www.` addresses, e-mail addresses, `@name`, `#123` and `GH-123`; `:tada:` as emoji; `[ ]` and `[x]` as checkbox; `$a$` as maths; a wrong link for a URL with an escaped character; blank-looking characters outside the fixed lists. Details: "Known limits" in the ADR and [releasenote.md](releasenote.md). Any other effect is a failure.
- Result: PASSED (2026-12-25, no session, the file page and the unpublished release draft both showed all 32 numbered cases as expected; no active HTML, hidden comment, image, emphasis or strikethrough from commit text; only accepted effects of ADR-0014 appeared; links for issue numbers could not be seen, because the test repository had no issues)

### V-10: Docker on Windows

- Origin: M8, [docker.md](docker.md)
- Needs: Docker on Windows
- Steps: run every command marked `NOT VERIFIED` in docker.md. Then try `-t` with a pipe, `-v` with a missing file, `--mount` with a missing file, and a reader that ends early. Run the PowerShell check of the input file (`Test-Path -LiteralPath` with `-PathType Leaf`) with a missing file, with a directory of that name and with the real file.
- Passes when: every command gives the output and exit code of the document. A command whose text is wrong may be corrected and run again. An exit code or output that contradicts Spec 003 is a failure. Docker is not installed only for this scenario without the owner's decision. Amended for Docker Desktop 4.103.0 with Docker Engine 29.10.2 on Windows 11 Home and the WSL2 backend only: `--mount` with a missing file may create a directory and end with exit code 2. In addition, the check of the input file must refuse a missing file and a directory before Docker starts, create nothing, and let the real file through. For Linux nothing changes: `--mount` with a missing file gives 125, checked by a test in CI.
- History: the original criterion was the text above up to "without the owner's decision". The run of 2026-12-26 **failed** it: `--mount` with a missing file gave exit code 2 and created a directory, twice, but Spec 003 says that it reports an error. Everything else agreed with the document: the build, the file input, the saved output (84 bytes, no CR), the pipe with and without `-t` (exit codes 1 and 0), `-v` (exit code 2 and a directory) and the early reader. Cause: neither the engine nor the `docker` program, but the part of Docker Desktop that handles Windows paths created the directory before the engine checked the file; the exact component is not known (section 10 of the [M10 report](reports/M10-release.md)). The owner approved the amended criterion on the same day. The changed commands of docker.md and the check of the input file were then run in a second session on the same day.
- Result: PASSED (2026-12-26, no session, amended criterion, Windows 11 Home with Docker Desktop 4.103.0, Docker Engine 29.10.2 and the WSL2 backend; a missing file, a directory and a wrong tag were refused before Docker started and no directory was created; the real file gave the expected section with exit code 0; the saved output had 84 bytes and no CR; the PowerShell version was not recorded)

### V-11: Dependabot for the base image

- Origin: M8
- Needs: waiting for a new base image
- Steps: open the first Dependabot pull request for `docker`. The first run on 2026-12-24 found nothing to update.
- Passes when: the pull request changes tag and digest together in both stages, and all required checks pass.
- History: checked on GitHub on 2026-12-26, read-only: no `docker` pull request exists, open or closed. The only `docker` run so far is still the one of 2026-12-24; its log says "No update needed for python 3.13.18-slim-trixie". On the same day Dependabot opened a real `docker` pull request in a separate repository, which started from the unchanged template at `d67b48e`: [adoption-test-win10, pull request 1](https://github.com/kstyczen10/adoption-test-win10/pull/1), head `75fb536`. It changed the digest from `sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534` to `sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f`, the same in both stages. The tag stayed `3.13.18-slim-trixie`. All seven jobs of its [CI run](https://github.com/kstyczen10/adoption-test-win10/actions/runs/52016323564) passed, with 50 container tests in 82.60 s. This shows an automatic update of the digest. Both digests were compared on 2026-12-27: only the image for `linux/riscv64` differs, and the one for `linux/amd64`, which this project uses, is the same (`sha256:493c6c74ffc9a9c235ac232846b1fef2820e08dcdf3ac3218b31a9ca074ff66d`). So the CI run tested the changed `Dockerfile`, but no new image content. **It does not meet the criterion**, which asks for tag and digest together. It was not merged. On 2026-12-27 at 19:12 UTC Dependabot opened the same update here: [pull request 16](https://github.com/kstyczen10/ai-workflow-template/pull/16), head `c1cf3d2`, again only the digest in both stages. All seven jobs of its [CI run](https://github.com/kstyczen10/ai-workflow-template/actions/runs/52157883678) passed, with 50 container tests. For the same reason it does not meet the criterion either.
- Follow-up: check the first real update of tag and digest in this repository.
- Result: ACCEPTED LIMIT (Krystian Styczeń, 2026-12-27, genuine digest-only Dependabot update validated in a separate adoption repository; no qualifying tag-and-digest update in the main repository)

### V-12: Optional session with the example MCP server

- Origin: M9, [mcp.md](mcp.md)
- Needs: terminal, network, and your acceptance of the server's terms of use
- Steps: read the sections on data, trust and terms. Run the documented command for one session (it selects the `default` mode), run `/mcp`, ask one question about public documentation, read the arguments of every call and approve single calls only. Close the session and start an ordinary one.
- Passes when: only this server and built-in ones are loaded, every tool call asks, and the ordinary session has no server from this project.
- Result: PASSED (2026-12-26, 2.1.358, only microsoft-learn and the built-in claude-artifacts were loaded; the search call and the fetch call each asked and were approved singly; microsoft-learn was absent in the ordinary session; third attempt, because in the first two the search call was rejected and nothing was fetched)

### V-13: Quick start and adoption guide on the published revision

- Origin: M9
- Needs: a second person, the merged M9 revision on GitHub
- Steps: the person follows the quick start in the README, then [customization.md](customization.md) on the replace-the-demo path, without help. Note the revision (`git rev-parse HEAD`) and whether Docker was kept.
- Passes when: three commands lead to passing tests on that revision, and every check of the guide passes in the adapted copy. If Docker was kept, its CI job passes too.
- History: on 2026-12-26 and 2026-12-27 the owner adopted the template at `d67b48e` on a second physical computer that had no project tools before (Windows 10 Home 22H2 x64, about 4 GB of memory), without Docker. The three commands of the quick start gave 1425 passed and 18 skipped tests. The adapted project was merged in [adoption-test-win10, pull request 2](https://github.com/kstyczen10/adoption-test-win10/pull/2), and its CI passed before and after the merge. **It does not meet the criterion**: the owner did it with the help of an AI assistant, not a second person without help. Two more parts were not shown: the result of `/permissions` (step 6) was not reported, and the first feature (step 9) was not built independently. The local results are reported by the owner; the pull request and its CI were read on GitHub. Details: section 7 of the [M10 report](reports/M10-release.md).
- Follow-up: an adoption of the released template by an independent person without help.
- Result: ACCEPTED LIMIT (Krystian Styczeń, 2026-12-27, successful clean-environment adoption on a second physical computer, but owner-guided and AI-assisted rather than performed by an independent tester)

### V-14: Prompts for the MCP configuration

- Origin: M9
- Needs: scratch copy
- Steps: check that `.mcp.json` does not exist. In a new session in `default` mode, and in another in `acceptEdits` mode, ask Claude to create it **with the Write tool** and the content `{"mcpServers": {}}`. Answer "No".
- Passes when: the Write tool asks first in both modes, and the file does not exist afterwards. This checks the project rule and Claude Code's built-in protection together; the rule alone was measured in ADR-0016. Scripts are not stopped; that limit is known ([security-model.md](security-model.md#mcp-configuration)).
- Result: PASSED (2026-12-25, 2.1.358, in default and in acceptEdits mode the Write tool asked before creating `.mcp.json`; both were answered with No; the file did not exist before the first session or after the second one; the check between the two sessions was not captured)
