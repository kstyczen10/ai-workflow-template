# Adapt this template to your project

Follow the steps in order. Each ends with a check; do not go on while it fails. Work on a branch, not on `main`.

**Do not commit before step 7.** The checks of steps 2 to 6 are checkpoints for unfinished work. They do not replace the full gate, which must
pass before every commit. Until then, keep all changes together on the adoption branch, and run `git add -A` after each passed check: some
checks see only files that Git knows, and `git diff` then shows only the changes of the current step. Staging is not approval to commit.
If `git rm` refuses a file because you changed it, discard your changes to that one file with
`git restore --staged --worktree <file>` and repeat the command.

The examples use a project called `acme-notes` with the Python package `acme_notes`: a distribution name may
contain a hyphen, an import name may not.

Two paths share these steps:

- **Replace the demo** (usual): your own package takes the place of `releasenote`.
- **Rename only**: you keep the demo's code under a new name.

"Full gate" below means every command of the table "Commands" in [AGENTS.md](../AGENTS.md).

## 1. Create your repository

**First decide whether the repository is public or private:** step 8 says which settings depend on this.

1. Use GitHub's **Use this template** button if the repository offers it, clone your new repository and enter its folder.
   Otherwise clone the template, enter its folder, point `origin` to your own empty repository
   (`git remote set-url origin <your URL>`), and push the unchanged `main` once (`git push -u origin main`).
2. Write down the commit of the template that you start from: `git rev-parse HEAD` in a clone of the template, or the latest commit on the
   template's page if you used the button, because your repository then has its own history. Step 4 may need it.
   Create a branch: `git switch -c chore/adopt-template`.
3. Git needs a name and an email address before the first commit; on a new computer both are missing. Set them yourself, for this
   repository only, because the permission rules deny `git config` to agents:

   ```shell
   git config user.name "<your name>"
   git config user.email "<your address>"
   ```

   Both become part of the history that everybody can read. To keep your address private, use the noreply address that GitHub shows in
   your account settings under *Emails*.
4. Install the Git hook: `uv run --locked pre-commit install`. It refuses commits to `main` and scans staged changes for secrets.
5. Run the tests before you change anything: `uv run --locked pytest`.

Branch protection, security settings and secrets are **not** copied. Step 8 sets them up.

**Check:** the tests pass. If they do not, solve that first; it is not caused by your changes. Skipped tests are no failure. On Windows,
an account that may not create symbolic links (`WinError 1314`) skips the tests that need them: 18 skipped tests instead of 7 in our
test on Windows 10. The Windows jobs in CI run them, so you do not need administrator rights for this.

## 2. Rename the package

First remove the test that keeps this guide and the template's documents complete. It describes the template, not your project, and
fails as soon as you change a name:

```shell
git rm -q tests/test_adoption_docs.py
```

If you do not want Docker, do the *Drop* part of step 3 now, before you replace names.

Replace-the-demo path: remove the demo and its tests, then add your package.

```shell
git rm -r -q src/releasenote docs/releasenote.md tests/test_cli.py tests/test_commits.py tests/test_messages.py tests/test_purity.py tests/test_rendering.py tests/test_version.py
```

- Create `src/acme_notes/__init__.py` with a docstring and `__version__ = "0.1.0"`.
- Add your first module and a test for it. The coverage gate needs code that is tested.
- In `tests/test_smoke.py`, replace `import releasenote` and `releasenote.__version__` with your import name, and
  `version("releasenote")` with your distribution name.
- `tests/test_purity.py` was removed because it forbids network and subprocesses in the demo. Write a similar test only if
  your project has such a rule.

Rename-only path: move the folder with `git mv src/releasenote src/<name>`, then replace `releasenote` and
`RELEASENOTE` in every file of the groups *Package*, *Demo*, *Docker* and *Rules* in the
[table below](#where-the-names-are). Rename `docs/releasenote.md` too and correct links to it. Do not change
the groups *Samples* and *History*, and leave links to ADR files as they are, because those files keep their names.
Then run `uv run --locked ruff check --fix` and `uv run --locked ruff format`, because the order of imports and the line
lengths can change.

Both paths, in `pyproject.toml`:

| Key | New value |
|---|---|
| `[project]` `name`, `description`, `authors` | yours; the distribution name (`acme-notes`) |
| `[project]` `dependencies` | what your package needs; add with `uv add`, not by hand |
| `[tool.hatch.version]` `path` | `src/acme_notes/__init__.py` |
| `[tool.coverage.run]` `source` | `["acme_notes"]`, the import name |

Keep the table `[tool.uv]`. It pins the seven tools that build the project today and does not depend on its name or on Docker. You update it by hand:
[Build tools](quality-gates.md#build-tools). If you change the build backend, replace the pins and the list in `tests/test_build_constraints.py`.

If the distribution and import names differ by more than `-` and `_`, tell Hatchling which folder to package
(`[tool.hatch.build.targets.wheel] packages`). Then update the lockfile once, without `--locked`:

```shell
uv lock
uv sync --locked
```

**Check:** `uv lock --check` passes, and `uv run --locked pytest tests/test_smoke.py --no-cov` passes.

## 3. Decide about Docker

- **Keep:** in the files of the group *Docker*, replace the name. `.dockerignore` lists every module by name, and
  a test compares it with `src/`. If your package has dependencies, the Dockerfile must install them too; it
  now installs only the package. Keep `docker/build-constraints.txt` equal to the pins in `pyproject.toml`; a test compares them. The tests in `tests/container/` check the demo's behaviour: rewrite them for
  your program. Replace the name in the container section of `docs/quality-gates.md` now too, because the check below uses it.
- **Drop:** remove everything together, or the gates and required checks no longer fit:

  ```shell
  git rm -r -q Dockerfile .dockerignore docker docs/docker.md tests/container tests/test_docker_files.py
  ```

  Also delete the job `docker` in `.github/workflows/ci.yml`, the entry `package-ecosystem: docker` in
  `.github/dependabot.yml`, and the parts about containers in `docs/quality-gates.md`, `docs/architecture.md` and `README.md`. In
  step 8, do not require the check `Docker image (build and test)`. Keep the section *Build tools* in `docs/quality-gates.md` and the pins in `pyproject.toml`.

**Check:** `uv run --locked pytest --ignore=tests/test_links.py` passes. This is a checkpoint only: documents still link to deleted
files, so the full gate would fail and you must not commit yet. The link test comes back in step 4. If you keep Docker, also build the
image and run the container tests as shown in [quality-gates.md](quality-gates.md). No container test may be skipped then.
Without Docker on Linux, the CI job `Docker image (build and test)` checks this in step 8; it
must pass before you merge.

## 4. Reset the project documents

1. Rewrite `README.md`, `docs/requirements.md` and `docs/roadmap.md` for your project. Update the layout and the demo section
   of `docs/architecture.md`, and `docs/quality-gates.md` where it names the demo.
2. `LICENSE`: the MIT license asks you to keep the existing copyright notice in copies of the template. Add your
   own line below it. If your project uses another license, keep the notice in a separate file.
3. `SECURITY.md`: scope, supported versions and contact. `CONTRIBUTING.md`: your rules for contributions; delete its last section.
4. History of the template, group *History*. Choose one:
   - Keep it as an example. Add a sentence to your README that it documents the template. If you dropped Docker or renamed or removed
     a document, correct the links to it as described below; without Docker, `docs/reports/M8-docker.md` links to `docs/docker.md`.
   - Delete the specs and reports together:
     `git rm -r -q specs/0* docs/reports/M*`. Set `REVIEWS_DIRS` and `REVIEWED_CODE` in
     `tests/framework/test_agents.py` to `{}`, because that test checks the stored reviews. Correct the links to
     the deleted files as described below; `docs/verification.md` links to a report until number 6 is done, and so does
     `docs/docker.md` if you keep Docker.
   - Keep the ADRs in both cases. They explain why the framework works as it does, and other files link to them.
     Do not renumber them; your first ADR gets the next number.

   In both cases, a link to a file that is gone or has a new name gets one of these replacements. Change only the link, not what the
   record says, and do not exclude files from the link test:
   - the same file in the template at the commit from step 1: `https://github.com/<owner>/<template>/blob/<commit>/docs/docker.md`;
   - or plain text, for example "`docs/docker.md` (removed in this project)".
5. Rewrite `docs/reports/LATEST.md` with your own first status. Agents read it at the start of every session.
6. `docs/verification.md`: remove the scenarios that no longer apply: V-9 if you replaced the demo, V-10 and V-11 if you dropped
   Docker, and V-13, which tests this guide. **Set the result of every remaining scenario to `NOT RUN` and delete its `History` and
   `Follow-up` lines.** The recorded results belong to the template; nobody has checked your project yet. In the introduction, delete the
   sentence about checks that were already observed in M3, and in the steps of V-11 the one about the first run. If you keep Docker, also remove "run by hand on Windows" with its date and
   versions from `docs/docker.md`. Keep the text of the criteria.
7. `CHANGELOG.md`: delete everything below the title; it is the history of the template. Your first release adds the first section.
8. `docs/releasing.md`: replace the names, and remove the paragraph about the template's first release and the section *What was tried*. If you
   removed the demo, `releasenote` is gone too: describe how you write the changelog instead, and remove the link to `docs/releasenote.md`.

**Check:** `uv run --locked pytest` passes. `tests/test_links.py` names every link that points to a deleted file or heading.

## 5. Adjust the agent rules

- `AGENTS.md`: the sections *Project*, *Coding conventions* and *Testing* name the demo, its "standard library only" rule and its
  coverage path. The index must link only to files that exist. Keep the security, Git and approval sections.
- `CLAUDE.md`: usually no change. Both files together stay within 200 lines; a test checks this.
- `.claude/agents/security-reviewer.md` and `docs/agents.md`: replace `src/releasenote` with your path. The line covers network
  **and** subprocesses: if your package may use one of them, remove only that word.

The project rules make Claude Code's file tools ask before they edit `AGENTS.md`, `CLAUDE.md` and `.claude/**`, but not `docs/agents.md`. Read
each change before you approve it.

**Check:** `uv run --locked pytest tests/test_agent_instructions.py tests/framework/test_agents.py --no-cov` passes.

## 6. Adjust permissions safely

The policy is in `.claude/settings.json`, its reasons and gaps in [security-model.md](security-model.md). Rules reduce
mistakes; they are not a sandbox.

| List | Meaning | Put here |
|---|---|---|
| `allow` | runs without asking | exact, repeatable commands of your project that only read or build |
| `ask` | a person decides each time | commits, pushes, dependencies, deployments, edits of configuration |
| `deny` | is refused | what no agent should do here |

`deny` wins over `ask`, and `ask` wins over `allow`.

**Add a command.** For example, to let an agent start your program's help, add both shells to `allow`:

```json
[
  "Bash(uv run --locked python -m acme_notes --help)",
  "PowerShell(uv run --locked python -m acme_notes --help)"
]
```

1. Write the exact command. Use a trailing ` *` only if **every** possible argument is harmless. A wildcard after an
   interpreter, a package runner or a script (`python *`, `npx *`) allows any program.
2. A hash test protects the reviewed rules. Add each new rule to `APPROVED_ADDITIONS` in
   `tests/framework/test_hook_registration.py`, with a comment that says who approved it. A failing hash test means
   that a rule changed; do not just replace the hash.
3. Propose the change in its own pull request.

**Keep every existing `ask` and `deny` rule**, `disableSkillShellExecution`, `disableBypassPermissionsMode` and the hooks, unless you replace the
control with a stronger one. The most important ones:

- `deny` for merging, force pushes, history rewriting, recursive deletion, `git config`, web downloads (`curl`, `wget` and the PowerShell
  commands) and reading of secrets;
- `ask` for commits, pushes, tags, pull requests, releases, `gh api` (it can merge too), dependencies, `WebFetch`, and edits of `.claude/**`, `.github/**`,
  `pyproject.toml`, the instruction files and `.mcp.json`.

If a hook blocks something you need, run that command yourself or change the hook with a test. Do not switch hooks
off to finish a task.

**Personal rules** belong in `.claude/settings.local.json`, which Git ignores. They are added to the project rules and cannot
lift a `deny`, but they can allow more than the team reviewed. `disableAllHooks` there would also switch off the guards.

**What the layers cannot do:** shell rules match command text; hooks see shell commands and file tools; neither sees what a started
program does. MCP tools are covered by neither; they need their own `mcp__` rules ([mcp.md](mcp.md)). For untrusted code, use a container or a virtual machine. No rule or hook
checks `docker` commands, and in `auto` mode one may run without a prompt: see known gap 17 in [security-model.md](security-model.md#known-gaps).

**Test a rule without harm.** Use a scratch copy without a remote and with dummy data. Ask for a harmless form of the command, for
example `gh pr merge --help` for a denied merge. Confirm the message, then check that nothing changed.

MCP is off. Read [mcp.md](mcp.md) before you change that.

**Check:** `uv run --locked pytest tests/test_claude_settings.py tests/framework --no-cov` passes, and `/permissions` in Claude Code
shows your rules.

## 7. Search for leftovers

```shell
git grep -n -i -E "releasenote|krystian|kstyczen|ai[- ]workflow[- ]template"
```

Only files of the groups *Samples* and *History*, links to ADR files, the notice in `LICENSE`, and this guide may remain. Then delete the
guide and the links to it in `AGENTS.md`, `README.md`, `CONTRIBUTING.md` and `docs/requirements.md`:

```shell
git rm -q docs/customization.md
```

Stage everything with `git add -A`, so that the gate and the secret scan see all files.

**Check:** the full gate passes, now with every test. pre-commit corrects blank lines and line endings by itself and then reports a failure
once; stage the corrections and run it again. This is normal on Windows, where some editors and PowerShell commands write CRLF line endings:
Git stores LF because of `.gitattributes`, but the file in your folder keeps CRLF until the hook corrects it.

Only then commit the whole adoption. Run `uv sync --locked` first: the tests on Python 3.13 leave `.venv` on that version, and on Windows
the commit hook then fails, because it cannot replace the environment it runs from. Then, for example,
`git commit -m "chore: adapt the template"`. An agent asks for your approval first.

## 8. Configure GitHub

**In a private repository, some of these settings may be missing.** This was read in GitHub's documentation on 2026-12-26 and not tried in a
private repository:

| Setting | What GitHub documents | Not confirmed |
|---|---|---|
| Private vulnerability reporting | Described for [public repositories](https://docs.github.com/en/code-security/security-advisories/working-with-repository-security-advisories/configuring-private-vulnerability-reporting-for-a-repository) only | - |
| Protected branches | For personal accounts, the [plans page](https://docs.github.com/en/get-started/learning-about-github/githubs-plans) lists them in private repositories as part of GitHub Pro, not of GitHub Free | Whether a ruleset can replace them on GitHub Free; organization accounts: check your plan |
| Dependabot version updates | The pages that we read name no limit for private repositories | That there is none |

Without private vulnerability reporting, skip number 3 and name another private contact in `SECURITY.md`. If you cannot protect `main`, the check of this
step is **not** met: use a public repository or a plan that has the setting, or write down that nothing on GitHub stops a direct push to `main`.

1. Push your branch, open the pull request and wait for the checks. GitHub offers a check for selection only after it has run once.
2. Protect `main` as described in [quality-gates.md](quality-gates.md): pull request required, the listed checks required (without the Docker
   check if you dropped it), no force push, no deletion, and no bypass for administrators.
3. Turn on private vulnerability reporting, which `SECURITY.md` refers to.
4. Check that Dependabot is active. No repository secrets are needed.

**Check:** the pull request shows the checks as required, and the settings page of the branch rule shows every item of number 2. Do not test
this with a real push to `main`: if the protection is missing, the push succeeds.

Then read the pull request as a reviewer would, and merge it yourself.

## 9. Build the first feature

Follow [workflow.md](workflow.md): `/write-spec`, approval, plan, implementation, review, `/prepare-pr`. This also shows
whether your rules ask at the right moments.

## Where the names are

A test compares this table with the repository. `*` stands for any text.

| Files | Group | What to do |
|---|---|---|
| `pyproject.toml`, `uv.lock` | Package | Edit (step 2); create the lockfile again with `uv lock` |
| `src/releasenote/*`, `docs/releasenote.md`, `tests/test_cli.py`, `tests/test_commits.py`, `tests/test_messages.py`, `tests/test_purity.py`, `tests/test_rendering.py`, `tests/test_version.py` | Demo | Delete or rename (step 2) |
| `tests/test_smoke.py` | Package | Edit (step 2) |
| `Dockerfile`, `.dockerignore`, `docker/build-constraints.txt`, `docs/docker.md`, `tests/test_docker_files.py`, `tests/container/*`, `.github/workflows/ci.yml` | Docker | Edit, or remove all together (step 3) |
| `AGENTS.md`, `.claude/agents/security-reviewer.md`, `docs/agents.md` | Rules | Edit (step 5) |
| `README.md`, `CONTRIBUTING.md`, `LICENSE`, `SECURITY.md`, `docs/architecture.md`, `docs/quality-gates.md`, `docs/releasing.md`, `docs/requirements.md`, `docs/roadmap.md`, `docs/verification.md` | Documents | Edit (step 4) |
| `CHANGELOG.md` | Documents | Rewrite: keep only the title (step 4) |
| `specs/README.md`, `tests/framework/test_agents.py`, `tests/framework/test_spec_templates.py`, `tests/fixtures/agent-samples/*` | Samples | Keep: the name is only example text (exception: step 4 for deleted reports) |
| `specs/0*`, `docs/reports/M*` | History | Keep or delete together (step 4) |
| `docs/adr/*` | History | Keep (step 4) |
| `docs/reports/LATEST.md` | Documents | Rewrite (step 4) |
| `docs/customization.md`, `tests/test_adoption_docs.py` | This guide | Delete the test first (step 2) and the guide at the end (step 7) |

## Other languages

The guide assumes Python with uv. The parts that depend on it are `pyproject.toml`, `uv.lock`, Ruff, pytest, the coverage script, the
formatter hook, the CI jobs and the commands in the permission rules. The hooks themselves need uv and Python on every
developer machine. The workflow, specs, ADRs, reviewers and approval rules do not depend on the language. Moving to
another language was not tested.
