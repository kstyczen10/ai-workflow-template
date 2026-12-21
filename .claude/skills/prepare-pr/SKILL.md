---
name: prepare-pr
description: Review all branch changes (committed, staged, unstaged and untracked), run the quality gates and draft a pull request body from the template into build/pr/PR_BODY.md. Never commits, pushes or opens a PR. Manual use only.
argument-hint: "[base branch, default main]"
disable-model-invocation: true
---

# Prepare a pull request

Arguments: `$ARGUMENTS` is the base branch; use `main` if it is empty.

This skill only reviews and drafts. It never runs `git add`, `git commit`,
`git push`, `gh pr create` or `gh pr merge`. Those need the human's explicit approval
(H3 and H4 in `docs/workflow.md`), and merging is human-only.

## 1. Check the branch

- `git branch --show-current`. If it is the base branch (or `main`), stop: work
  must be on a `feat/`, `fix/`, `docs/`, `chore/` or `ci/` branch.

## 2. Collect every change, not only commits

Run each command and use its real output:

1. `git log --oneline <base>..HEAD` (commits on the branch)
2. `git diff <base>...HEAD --stat` and `git diff <base>...HEAD` (committed changes)
3. `git diff --cached --stat` and `git diff --cached` (staged, not committed)
4. `git diff --stat` and `git diff` (unstaged)
5. `git status --porcelain=v1 --untracked-files=all` (lists untracked files with `??`)

Read every untracked file with the Read tool; a file that cannot be read (a hook
or rule blocks it) is listed as "not reviewed" with the reason. Do not open files
that the protect_paths hook or deny rules protect.

Flag and stop for the human if any change or untracked file:

- has a protected name (`.env*`, `*.pem`, `*.key`, `secrets/`, `.ssh`, `.aws`);
- changes `.claude/**`, `.github/**`, `.pre-commit-config.yaml`, `pyproject.toml`,
  `uv.lock`, `AGENTS.md` or `CLAUDE.md` without a recorded approval;
- looks like generated output, a large binary or a local-only file.

## 3. Run the quality gates

Run the commands from `AGENTS.md` and record each exit status and summary line:
`uv lock --check`, `uv run --locked ruff check`, `uv run --locked ruff format --check`,
`uv run --locked pytest`, `uv run --locked pre-commit run --all-files`.
Never skip a failing gate or weaken a check. Report failures as failures.

## 4. Map the change to its spec

- Find the spec in `specs/NNN-*/` or the milestone in `docs/roadmap.md`.
- For each acceptance criterion: covered (test or evidence) or not covered.
- Tasks in `tasks.md` that are still unchecked.

## 5. Write the draft

- Use [.github/pull_request_template.md](../../../.github/pull_request_template.md):
  keep every heading in the same order and fill every section.
- Write it to `build/pr/PR_BODY.md` (gitignored). Overwrite only an earlier draft
  in that path.
- Tick a quality-gate box only for a gate that passed in step 3.
- Say which changes are not committed yet (staged, unstaged, untracked); they are
  not part of the pull request until the human approves a commit.
- Mark anything not run or not observed as NOT VERIFIED. Leave the AI-assistance
  review box for the human.
- End the body with the attribution line required for pull requests in this
  session, if any.

## 6. Finish

Report: the draft path, the gate results, uncommitted changes, flagged risks and
NOT VERIFIED items. Then ask the human for approval point H3, naming the exact
actions (commit with a proposed message, push to the branch, open or update the
pull request). Do nothing further until the human answers.
