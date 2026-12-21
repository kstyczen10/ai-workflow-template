"""Preflight for the prepare-pr skill: classify every change before any content is read.

Covers committed (since the merge base), staged, unstaged and untracked changes,
including both names of renames and copies. Output is metadata only: path names,
statuses, categories and reasons, never file content.

What runs:
- Git metadata commands: ref checks, `diff --raw` (modes, blob IDs, statuses),
  `diff --numstat` (binary detection), `ls-files`, and `cat-file --batch-check`
  (blob type and size). All diffs use `--no-ext-diff --no-textconv`. Git itself
  reads blob and file bytes internally to compute `--numstat`; only counts leave it.
- `os.lstat` on working-tree paths, which never follows links.
- A bounded local probe: for a regular, non-protected file within the size limit,
  at most PROBE_BYTES bytes are read without following links, to look for a NUL
  byte (the heuristic Git uses). Only a yes/no result is kept.

Categories, highest first (a later category never overrides an earlier one):
- protected: secret or credential path (same rules as the M4 hooks, including
  `.config/gh`), a path inside `.git/`, also as the old name of a rename. Never read.
- special: symbolic link, submodule, junction or other non-regular file, now or in
  the diffed history. Never read.
- large: a working-tree file or any diffed blob over the size limit. Never read.
- binary: Git reports binary, the probe finds a NUL byte. Never read.
- unverified: the probe could not check the file. Never read.
- sensitive: matches an `Edit(...)` ask rule in `.claude/settings.json` (agent
  configuration, CI, dependencies, instructions). Read only after the human
  confirms the change was approved. Only text files within the limit get here, so
  that approval cannot unlock a binary, large or special file.
- safe: may be read.

Exit codes: 0 all safe, 2 stop (invalid refs or a protected path), 3 human
decision needed (any other category). Output: JSON on stdout.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import stat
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
PROBE_BYTES = 8000
BASE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,199}$")
BRANCH_PREFIXES = ("feat/", "fix/", "docs/", "chore/", "ci/")
EXTRA_SENSITIVE = (".gitignore", ".gitattributes", "SECURITY.md", ".mcp.json")
METADATA_COMMANDS = ("symbolic-ref", "rev-parse", "merge-base", "diff", "ls-files", "cat-file")
DIFF_SAFETY = ("--no-ext-diff", "--no-textconv")
SPECIAL_MODES = ("120000", "160000")  # symbolic link, submodule
NULL_ID = re.compile(r"^0+$")


class PreflightError(Exception):
    """Invalid repository state or refs: stop."""


def git(*args: str, cwd: Path, stdin: str | None = None) -> str:
    """Run a Git metadata command without pagers, external diff tools or prompts."""
    if args[0] not in METADATA_COMMANDS:
        raise PreflightError(f"not a metadata command: git {args[0]}")
    if args[0] == "cat-file" and not args[1].startswith("--batch-check="):
        raise PreflightError("only `git cat-file --batch-check=...` is allowed")
    command = ["git", "--no-pager", "--literal-pathspecs", "-c", "core.quotepath=off", *args]
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_EXTERNAL_DIFF": ""}
    result = subprocess.run(  # noqa: S603 - fixed git metadata commands, no shell
        command,
        cwd=cwd,
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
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


def parse_raw(output: str) -> list[dict]:
    """Parse `--raw -z --no-abbrev` output: modes, blob IDs, status and paths."""
    fields = output.split("\0")
    entries, index = [], 0
    while index < len(fields) and fields[index].startswith(":"):
        old_mode, new_mode, old_id, new_id, status = fields[index][1:].split(" ")
        if status[:1] in ("R", "C"):
            old_path, path, index = fields[index + 1], fields[index + 2], index + 3
        else:
            old_path, path, index = None, fields[index + 1], index + 2
        entries.append({"status": status[:1], "path": path, "old_path": old_path,
                        "modes": (old_mode, new_mode), "ids": (old_id, new_id)})  # fmt: skip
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


def blob_sizes(root: Path, ids: set[str]) -> dict[str, int]:
    """Size of each blob, from object metadata only (`--batch-check`)."""
    if not ids:
        return {}
    output = git("cat-file", "--batch-check=%(objectname) %(objecttype) %(objectsize)",
                 cwd=root, stdin="\n".join(sorted(ids)) + "\n")  # fmt: skip
    sizes = {}
    for line in output.splitlines():
        parts = line.split(" ")
        if len(parts) == 3 and parts[1] == "blob":
            sizes[parts[0]] = int(parts[2])
    return sizes


def collect(root: Path, merge_base: str) -> dict[str, dict]:
    sources = {
        "committed": ("-M", merge_base, "HEAD"),
        "staged": ("--cached", "-M"),
        "unstaged": (),
    }
    changes: dict[str, dict] = {}
    for source, args in sources.items():
        raw = git("diff", *DIFF_SAFETY, "--raw", "--no-abbrev", "-z", *args, cwd=root)
        binary = parse_numstat_binary(git("diff", *DIFF_SAFETY, "--numstat", "-z", *args, cwd=root))
        for item in parse_raw(raw):
            entry = changes.setdefault(
                item["path"],
                {"path": item["path"], "sources": [], "statuses": [], "modes": [], "ids": []},
            )
            entry["sources"].append(source)
            entry["statuses"].append(item["status"])
            entry["modes"] += [m for m in item["modes"] if m != "000000"]
            entry["ids"] += [i for i in item["ids"] if not NULL_ID.match(i)]
            if item["old_path"]:
                entry["old_path"] = item["old_path"]
            if item["path"] in binary:
                entry["binary"] = True
    for path in git("ls-files", "--others", "--exclude-standard", "-z", cwd=root).split("\0"):
        if path:
            entry = changes.setdefault(
                path, {"path": path, "sources": [], "statuses": [], "modes": [], "ids": []}
            )
            entry["sources"].append("untracked")
            entry["statuses"].append("?")
    sizes = blob_sizes(root, {i for entry in changes.values() for i in entry["ids"]})
    for entry in changes.values():
        entry["blob_max"] = max((sizes.get(i, 0) for i in entry.pop("ids")), default=0)
    return changes


def is_special(info: os.stat_result) -> bool:
    """True for anything but a plain regular file (links, junctions, devices, dirs)."""
    return not stat.S_ISREG(info.st_mode) or bool(getattr(info, "st_reparse_tag", 0))


def probe_binary(target: Path, expected: os.stat_result) -> bool | None:
    """Read at most PROBE_BYTES without following links; True if a NUL byte is found.

    Returns None when the file cannot be checked safely (open failed, or it is no
    longer the regular file that `lstat` saw). The bytes are never returned.
    """
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(target, flags)
    except OSError:
        return None
    try:
        opened = os.fstat(descriptor)
        same = (opened.st_dev, opened.st_ino) == (expected.st_dev, expected.st_ino)
        if not same or is_special(opened):
            return None
        return b"\0" in os.read(descriptor, PROBE_BYTES)
    finally:
        os.close(descriptor)


def classify(entry: dict, root: Path, sensitive: list[str], max_bytes: int) -> None:
    paths = [entry["path"], *([entry["old_path"]] if entry.get("old_path") else [])]
    entry["sensitive"] = any(matches(p, pattern) for p in paths for pattern in sensitive)
    for path in paths:
        reason = secret_reason(path) or write_protected_reason(path)
        if reason:
            entry.update(category="protected", reason=reason)
            return

    if any(mode in SPECIAL_MODES for mode in entry.get("modes", [])):
        entry.update(category="special", reason="symbolic link or submodule in the diff")
        return
    target = root / entry["path"]
    try:
        info = os.lstat(target)  # never follows a link
    except FileNotFoundError:
        info = None  # deleted in the working tree: only blobs are diffed
    except OSError as exc:
        entry.update(category="unverified", reason=f"cannot inspect: {exc.strerror}")
        return
    if info is not None and is_special(info):
        entry.update(category="special", reason="not a regular file (link or special file)")
        return
    size = max(entry.get("blob_max", 0), info.st_size if info is not None else 0)
    if size > max_bytes:
        entry.update(category="large", reason=f"{size} bytes (limit {max_bytes})")
        return
    if entry.get("binary"):
        entry.update(category="binary", reason="Git reports binary content")
        return
    if info is not None:
        found = probe_binary(target, info)
        if found is None:
            entry.update(category="unverified", reason="file type could not be checked")
            return
        if found:
            entry.update(category="binary", reason="NUL byte in the first bytes")
            return
    if entry["sensitive"]:
        entry.update(category="sensitive", reason="agent, CI or dependency configuration")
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
        entry.pop("modes", None)
        entry.pop("blob_max", None)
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
        "approvable_paths": [e["path"] for e in entries if e["category"] == "sensitive"],
        "never_read": [e["path"] for e in entries if e["category"] not in ("safe", "sensitive")],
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
