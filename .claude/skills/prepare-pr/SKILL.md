---
name: prepare-pr
description: Classify all branch changes (committed, staged, unstaged, untracked) with a preflight that outputs metadata only, review only safe content, run the quality gates and draft build/pr/PR_BODY.md. Never commits, pushes or opens a PR. Manual use only.
argument-hint: "[base branch, default main]"
disable-model-invocation: true
---

# Prepare a pull request

Arguments: `$ARGUMENTS` is the base branch; use `main` if it is empty. Pass it to the
preflight only as one word; the preflight rejects invalid names.

This skill only reviews and drafts. It never runs `git add`, `git commit`,
`git push`, `gh pr create` or `gh pr merge`. Those need the human's explicit approval
(H3 and H4 in `docs/workflow.md`), and merging is human-only.

## 1. Preflight with metadata-only output (always first)

Before any other command, and before reading any file or diff, run:

`uv run --locked python -I .claude/skills/prepare-pr/preflight.py --base <base>`

The script ([preflight.py](preflight.py)) outputs metadata only: names, statuses,
categories and reasons, never content. It runs Git metadata commands (`diff --raw`,
`--numstat`, `ls-files`, `cat-file --batch-check`, ref checks) with `--no-ext-diff
--no-textconv`; Git reads file bytes internally to count lines. It also reads at
most 8000 bytes of each non-protected regular file, without following links, to
detect binary content. It checks:

- the base branch name and ref; a detached HEAD, the base itself, `main` or a branch
  without a `feat/`, `fix/`, `docs/`, `chore/` or `ci/` prefix is rejected;
- every changed path from committed (since the merge base), staged, unstaged and
  untracked changes, including the old and new names of renames.

Each path gets one category, highest first: `protected` (secret or credential
path, including `.config/gh`, `.ssh`, `.aws`, `secrets/`, `.env*`, `*.pem`, `*.key`,
or `.git/`), `special` (symbolic link, submodule or other non-regular file), `large`
(working-tree file or any diffed blob over 1 MB), `binary`, `unverified` (type could
not be checked), `sensitive` (matches an `Edit(...)` ask rule in
`.claude/settings.json`, or `.gitignore`, `.gitattributes`, `SECURITY.md`,
`.mcp.json`; text within the limit only) or `safe`. The report lists `safe_paths`,
`approvable_paths` (the sensitive ones) and `never_read` (everything else).

## 2. Decide before reading

- Exit code 2 (`stop`): report the error or the protected paths (names only) and
  stop. Do not read them, diff them or mention their content. Ask the human to
  remove them from the change.
- Exit code 3 (`ask-human`): list `approvable_paths` and `never_read` and ask the
  human whether each change was approved. Read a path from `approvable_paths` only
  after the human says yes. Never read a path from `never_read`, even if the human
  approves; list it as "not reviewed".
- Exit code 0 (`safe`): continue.
- If the preflight cannot run (missing `uv`, error, denied), stop. Do not fall back
  to reading diffs.

## 3. Review safe content only

Use only paths from `safe_paths` (and `approvable_paths` the human approved), always
limited with `--` and literal pathspecs:

- `git log --oneline <merge_base>..HEAD` (commit subjects)
- `git --literal-pathspecs diff --no-ext-diff --no-textconv <merge_base> HEAD -- <paths>` (committed)
- `git --literal-pathspecs diff --no-ext-diff --no-textconv --cached -- <paths>` (staged)
- `git --literal-pathspecs diff --no-ext-diff --no-textconv -- <paths>` (unstaged)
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
