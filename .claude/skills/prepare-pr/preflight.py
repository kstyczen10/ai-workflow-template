"""Metadata-only preflight for the prepare-pr skill.

Classifies every changed path of the current branch before any file content or
full diff is read: committed (since the merge base), staged, unstaged and
untracked changes, including both sides of renames and copies. It runs only Git
metadata commands (`--name-status`, `--numstat`, `ls-files`, ref checks) and
`os.stat`; it never opens a changed file.

Categories, highest first:
- protected: secret or credential path (same rules as the M4 hooks, including
  `.config/gh`) or a path inside `.git/`. Never read.
- sensitive: matches an `Edit(...)` ask rule in `.claude/settings.json` (agent
  configuration, CI, dependencies, instructions). Read only after the human
  confirms the change was approved.
- binary or large: not read; listed for the human.
- safe: may be read.

Exit codes: 0 all safe, 2 stop (invalid refs or a protected path), 3 human
decision needed (sensitive, binary or large paths). Output: JSON on stdout.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / ".claude" / "hooks"))
try:
    from _hooklib import secret_reason, write_protected_reason
except ImportError:  # pragma: no cover - checked by tests
    print(json.dumps({"decision": "stop", "error": "cannot load _hooklib"}))
    sys.exit(2)

EXIT_OK, EXIT_STOP, EXIT_REVIEW = 0, 2, 3
MAX_BYTES = 1_000_000
BASE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,199}$")
BRANCH_PREFIXES = ("feat/", "fix/", "docs/", "chore/", "ci/")
EXTRA_SENSITIVE = (".gitignore", "SECURITY.md", ".mcp.json")
METADATA_COMMANDS = ("symbolic-ref", "rev-parse", "merge-base", "diff", "ls-files")


class PreflightError(Exception):
    """Invalid repository state or refs: stop."""


def git(*args: str, cwd: Path) -> str:
    """Run a Git metadata command without pagers, external diff tools or prompts."""
    if args[0] not in METADATA_COMMANDS:
        raise PreflightError(f"not a metadata command: git {args[0]}")
    command = ["git", "--no-pager", "-c", "core.quotepath=off", *args]
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_EXTERNAL_DIFF": ""}
    result = subprocess.run(  # noqa: S603 - fixed git metadata commands, no shell
        command, cwd=cwd, capture_output=True, text=True, encoding="utf-8", env=env, check=False
    )
    if result.returncode != 0:
        raise PreflightError(f"git {args[0]} failed: {result.stderr.strip()[:200]}")
    return result.stdout


def sensitive_patterns(root: Path) -> list[str]:
    settings = json.loads((root / ".claude" / "settings.json").read_text(encoding="utf-8"))
    patterns = [
        rule[len("Edit(") : -1]
        for rule in settings["permissions"]["ask"]
        if rule.startswith("Edit(") and rule.endswith(")")
    ]
    return [*patterns, *EXTRA_SENSITIVE]


def matches(path: str, pattern: str) -> bool:
    if pattern.endswith("/**"):
        prefix = pattern[:-3]
        return path == prefix or path.startswith(prefix + "/")
    return fnmatch.fnmatchcase(path, pattern)


def check_refs(base: str, root: Path) -> dict[str, str]:
    if not BASE_NAME.match(base) or ".." in base or base.endswith((".lock", "/")):
        raise PreflightError(f"invalid base branch name: {base!r}")
    try:
        branch = git("symbolic-ref", "--quiet", "--short", "HEAD", cwd=root).strip()
    except PreflightError:
        raise PreflightError("detached HEAD: check out a feature branch first") from None
    if branch == base or branch in ("main", "master"):
        raise PreflightError(f"current branch {branch!r} is the base or a protected branch")
    if not branch.startswith(BRANCH_PREFIXES):
        raise PreflightError(f"branch {branch!r} does not use an allowed prefix")
    base_sha = git("rev-parse", "--verify", "--quiet", "--end-of-options", f"{base}^{{commit}}",
                   cwd=root).strip()  # fmt: skip
    merge_base = git("merge-base", base_sha, "HEAD", cwd=root).strip()
    return {"branch": branch, "base": base, "base_sha": base_sha, "merge_base": merge_base}


def parse_name_status(output: str) -> list[tuple[str, str, str | None]]:
    """Parse `--name-status -z` output into (status, path, old_path)."""
    fields = output.split("\0")
    entries, index = [], 0
    while index < len(fields) and fields[index]:
        status = fields[index]
        if status[:1] in ("R", "C"):
            entries.append((status[:1], fields[index + 2], fields[index + 1]))
            index += 3
        else:
            entries.append((status[:1], fields[index + 1], None))
            index += 2
    return entries


def parse_numstat_binary(output: str) -> set[str]:
    """Return paths that `--numstat -z` reports as binary (`-` counts)."""
    fields = output.split("\0")
    binary, index = set(), 0
    while index < len(fields) and fields[index]:
        counts = fields[index].split("\t")
        if len(counts) == 3 and counts[2]:
            path, step = counts[2], 1
        else:  # rename or copy: counts, empty path, then old and new paths
            path, step = fields[index + 2], 3
        if counts[0] == "-" and counts[1] == "-":
            binary.add(path)
        index += step
    return binary


def collect(root: Path, merge_base: str) -> dict[str, dict]:
    sources = {
        "committed": ("diff", "--no-ext-diff", "-M", "-z", merge_base, "HEAD"),
        "staged": ("diff", "--no-ext-diff", "--cached", "-M", "-z"),
        "unstaged": ("diff", "--no-ext-diff", "-z"),
    }
    changes: dict[str, dict] = {}
    for source, args in sources.items():
        names = parse_name_status(git(*args[:2], "--name-status", *args[2:], cwd=root))
        binary = parse_numstat_binary(git(*args[:2], "--numstat", *args[2:], cwd=root))
        for status, path, old in names:
            entry = changes.setdefault(path, {"path": path, "sources": [], "statuses": []})
            entry["sources"].append(source)
            entry["statuses"].append(status)
            if old:
                entry["old_path"] = old
            if path in binary:
                entry["binary"] = True
    for path in git("ls-files", "--others", "--exclude-standard", "-z", cwd=root).split("\0"):
        if path:
            entry = changes.setdefault(path, {"path": path, "sources": [], "statuses": []})
            entry["sources"].append("untracked")
            entry["statuses"].append("?")
    return changes


def classify(entry: dict, root: Path, sensitive: list[str], max_bytes: int) -> None:
    paths = [entry["path"], *([entry["old_path"]] if "old_path" in entry else [])]
    for path in paths:
        reason = secret_reason(path) or write_protected_reason(path)
        if reason:
            entry.update(category="protected", reason=reason)
            return
    for path in paths:
        if any(matches(path, pattern) for pattern in sensitive):
            entry.update(category="sensitive", reason="agent, CI or dependency configuration")
            return
    if entry.get("binary"):
        entry.update(category="binary", reason="binary content")
        return
    target = root / entry["path"]
    try:
        info = os.lstat(target)  # metadata only; the file is never opened
    except FileNotFoundError:
        info = None
    if info is not None and not os.path.isfile(target):
        entry.update(category="binary", reason="not a regular file (link or special file)")
    elif info is not None and info.st_size > max_bytes:
        entry.update(category="large", reason=f"{info.st_size} bytes")
    else:
        entry.update(category="safe", reason="")


def preflight(base: str, root: Path, max_bytes: int = MAX_BYTES) -> tuple[int, dict]:
    try:
        refs = check_refs(base, root)
        changes = collect(root, refs["merge_base"])
    except PreflightError as exc:
        return EXIT_STOP, {"decision": "stop", "error": str(exc)}
    sensitive = sensitive_patterns(ROOT)  # the policy shipped with this skill
    for entry in changes.values():
        classify(entry, root, sensitive, max_bytes)
    entries = sorted(changes.values(), key=lambda e: e["path"])
    categories = {e["category"] for e in entries}
    if "protected" in categories:
        decision, code = "stop", EXIT_STOP
    elif categories - {"safe"}:
        decision, code = "ask-human", EXIT_REVIEW
    else:
        decision, code = "safe", EXIT_OK
    report = {
        "decision": decision,
        **refs,
        "changes": entries,
        "safe_paths": [e["path"] for e in entries if e["category"] == "safe"],
    }
    return code, report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="main")
    parser.add_argument("--max-bytes", type=int, default=MAX_BYTES)
    args = parser.parse_args(argv)
    root = Path(git("rev-parse", "--show-toplevel", cwd=Path.cwd()).strip())
    code, report = preflight(args.base, root, args.max_bytes)
    print(json.dumps(report, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
