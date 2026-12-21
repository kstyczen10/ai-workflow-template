---
name: prepare-pr
description: Classify all branch changes (committed, staged, unstaged, untracked) with a metadata-only preflight, review only safe content, run the quality gates and draft build/pr/PR_BODY.md. Never commits, pushes or opens a PR. Manual use only.
argument-hint: "[base branch, default main]"
disable-model-invocation: true
---

# Prepare a pull request

Arguments: `$ARGUMENTS` is the base branch; use `main` if it is empty. Pass it to the
preflight only as one word; the preflight rejects invalid names.

This skill only reviews and drafts. It never runs `git add`, `git commit`,
`git push`, `gh pr create` or `gh pr merge`. Those need the human's explicit approval
(H3 and H4 in `docs/workflow.md`), and merging is human-only.

## 1. Metadata-only preflight (always first)

Before any other command, and before reading any file or diff, run:

`uv run --locked python -I .claude/skills/prepare-pr/preflight.py --base <base>`

The script ([preflight.py](preflight.py)) uses only Git metadata (`--name-status`,
`--numstat`, `ls-files`, ref checks) and file sizes. It never opens a changed file.
It checks:

- the base branch name and ref; a detached HEAD, the base itself, `main` or a branch
  without a `feat/`, `fix/`, `docs/`, `chore/` or `ci/` prefix is rejected;
- every changed path from committed (since the merge base), staged, unstaged and
  untracked changes, including the old and new names of renames.

Each path gets one category: `protected` (secret or credential path, including
`.config/gh`, `.ssh`, `.aws`, `secrets/`, `.env*`, `*.pem`, `*.key`, or `.git/`),
`sensitive` (matches an `Edit(...)` ask rule in `.claude/settings.json`, or
`.gitignore`, `SECURITY.md`, `.mcp.json`), `binary`, `large` or `safe`.

## 2. Decide before reading

- Exit code 2 (`stop`): report the error or the protected paths (names only) and
  stop. Do not read them, diff them or mention their content. Ask the human to
  remove them from the change.
- Exit code 3 (`ask-human`): list the sensitive, binary and large paths and ask the
  human whether each change was approved and may be reviewed. Read a sensitive path
  only after the human says yes. Never read binary or large paths; list them as
  "not reviewed".
- Exit code 0 (`safe`): continue.
- If the preflight cannot run (missing `uv`, error, denied), stop. Do not fall back
  to reading diffs.

## 3. Review safe content only

Use only paths from `safe_paths` (and sensitive paths the human approved), always
limited with `--`:

- `git log --oneline <merge_base>..HEAD` (commit subjects)
- `git diff --no-ext-diff <merge_base> HEAD -- <paths>` (committed)
- `git diff --no-ext-diff --cached -- <paths>` (staged)
- `git diff --no-ext-diff -- <paths>` (unstaged)
- the Read tool for untracked safe files

If content looks like a credential (private key block, token, password, connection
string), stop: do not copy, quote or summarise it, report only the file and line
number, and ask the human. Never put secret values into the draft or the chat.

## 4. Run the quality gates

Run the commands from `AGENTS.md` and record each exit status and summary line:
`uv lock --check`, `uv run --locked ruff check`, `uv run --locked ruff format --check`,
`uv run --locked pytest`, `uv run --locked pre-commit run --all-files`.
Never skip a failing gate or weaken a check. Report failures as failures.

## 5. Map the change to its spec

- Find the spec in `specs/NNN-*/` or the milestone in `docs/roadmap.md`.
- For each acceptance criterion: covered (test or evidence) or not covered.
- Tasks in `tasks.md` that are still unchecked.

## 6. Write the draft

- Use [.github/pull_request_template.md](../../../.github/pull_request_template.md):
  keep every heading in the same order and fill every section.
- Write it to `build/pr/PR_BODY.md` (gitignored). Overwrite only an earlier draft
  in that path.
- Tick a quality-gate box only for a gate that passed in step 4.
- Say which changes are not committed yet (staged, unstaged, untracked); they are
  not part of the pull request until the human approves a commit.
- List paths not reviewed (binary, large, unapproved sensitive) and why.
- Mark anything not run or not observed as NOT VERIFIED. Leave the AI-assistance
  review box for the human.
- End the body with the attribution line required for pull requests in this
  session, if any.

## 7. Finish

Report: the draft path, the preflight decision, the gate results, uncommitted
changes, flagged risks and NOT VERIFIED items. Then ask the human for approval point
H3, naming the exact actions (commit with a proposed message, push to the branch,
open or update the pull request). Do nothing further until the human answers.
