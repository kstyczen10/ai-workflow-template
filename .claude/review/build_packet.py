"""Build a scoped review packet for the read-only reviewer subagents (M6).

The reviewer subagents have only Read, Grep and Glob. They do not run Git. The
main session runs this script, then tells a reviewer to read only the packet:

    uv run --locked python -I .claude/review/build_packet.py --base main
        [--approve PATH ...] [--context PATH ...]

Steps:
1. Run the prepare-pr preflight (classification of committed, staged, unstaged
   and untracked changes, including renames and deletions). A protected path stops
   the build: nothing is written.
2. Include `safe_paths`, plus `approvable_paths` the human approved (`--approve`).
   Every other change is excluded and listed with its reason; nothing is omitted
   silently.
3. Write `build/review/packet/`:
   - `PACKET.md` and `packet.json`: manifest of every change (included or excluded,
     with reason), context files, and coverage (`complete` or `incomplete`);
   - `changes.diff`: path-limited diffs of the included paths, per source
     (committed, staged, unstaged), with `--no-ext-diff --no-textconv` and literal
     pathspecs; untracked files as new-file diffs;
   - `files/<path>`: the current content of included paths that still exist;
   - `context/<path>`: extra files named with `--context`, classified with the
     same rules.

Exit codes: 0 packet complete, 3 packet written but incomplete (exclusions), 2 stop
(protected path, invalid refs, an `--approve` path that is not approvable, a
protected or missing context file). Output: JSON summary on stdout, never content.
"""

from __future__ import annotations

import argparse
import difflib
import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREFLIGHT_FILE = ROOT / ".claude" / "skills" / "prepare-pr" / "preflight.py"
_spec = importlib.util.spec_from_file_location("preflight", PREFLIGHT_FILE)
preflight = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(preflight)

EXIT_OK, EXIT_STOP, EXIT_INCOMPLETE = 0, 2, 3
OUT_DIR = Path("build") / "review" / "packet"
SOURCES = {
    "committed": ("-M", "{merge_base}", "HEAD"),
    "staged": ("--cached", "-M"),
    "unstaged": (),
}


class PacketError(Exception):
    """Refuse to build the packet."""


def diff_section(root: Path, source: str, merge_base: str, paths: list[str]) -> str:
    args = [a.format(merge_base=merge_base) for a in SOURCES[source]]
    return preflight.git(
        "diff", *preflight.DIFF_SAFETY, "--no-color", *args, "--", *paths, cwd=root
    )


def read_text(root: Path, path: str, max_bytes: int) -> str | None:
    """Content of a regular text file within the limit, or None (never follows links)."""
    target = root / path
    try:
        info = os.lstat(target)
    except OSError:
        return None
    if preflight.is_special(info) or info.st_size > max_bytes:
        return None
    if preflight.probe_binary(target, info) is not False:
        return None
    try:
        return target.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def new_file_diff(path: str, text: str) -> str:
    lines = difflib.unified_diff(
        [], text.splitlines(keepends=True), fromfile="/dev/null", tofile=f"b/{path}"
    )
    body = "".join(line if line.endswith("\n") else line + "\n" for line in lines)
    return f"diff --git a/{path} b/{path}\nnew file (untracked)\n{body}"


def classify_context(path: str, root: Path, sensitive: list[str], max_bytes: int) -> dict:
    entry = {"path": path, "sources": ["context"], "statuses": [], "modes": [], "blob_max": 0}
    if not (root / path).exists():
        raise PacketError(f"context file not found: {path}")
    preflight.classify(entry, root, sensitive, max_bytes)
    if entry["category"] == "protected":
        raise PacketError(f"context file is protected: {path}")
    entry.pop("modes", None)
    entry.pop("blob_max", None)
    return entry


def build(
    base: str,
    root: Path,
    approve: list[str],
    context: list[str],
    max_bytes: int = preflight.MAX_BYTES,
) -> tuple[int, dict]:
    code, report = preflight.preflight(base, root, max_bytes)
    if code == preflight.EXIT_STOP:
        error = report.get("error") or "protected paths in the change; remove them first"
        return EXIT_STOP, {"decision": "stop", "error": error,
                           "protected": [e["path"] for e in report.get("changes", [])
                                         if e["category"] == "protected"]}  # fmt: skip
    # --approve may name an approvable change or a context file; a context file is
    # still included only if it classifies as sensitive (text within the limit).
    unknown = sorted(set(approve) - set(report["approvable_paths"]) - set(context))
    if unknown:
        return EXIT_STOP, {"decision": "stop", "error": f"not approvable: {unknown}"}
    sensitive = preflight.sensitive_patterns(preflight.ROOT)
    try:
        contexts = [classify_context(p, root, sensitive, max_bytes) for p in context]
    except PacketError as exc:
        return EXIT_STOP, {"decision": "stop", "error": str(exc)}

    approved_changes = set(approve) & set(report["approvable_paths"])
    allowed = set(report["safe_paths"]) | approved_changes
    changes = []
    for entry in report["changes"]:
        item = {k: entry[k] for k in ("path", "sources", "statuses", "category")}
        if entry.get("old_path"):
            item["old_path"] = entry["old_path"]
        if entry["path"] in allowed:
            item.update(included=True, reason="approved sensitive path" if entry["path"]
                        in approve else "safe")  # fmt: skip
        else:
            reason = entry.get("reason") or "sensitive, not approved by the human"
            item.update(included=False, reason=f"{entry['category']}: {reason}")
        changes.append(item)

    out = root / OUT_DIR
    if out.exists():  # only the packet directory this script owns
        shutil.rmtree(out)
    (out / "files").mkdir(parents=True)

    texts: dict[str, str] = {}
    for change in changes:  # read and check content first; a failed read excludes the path
        if not change["included"] or not (root / change["path"]).exists():
            continue  # excluded, or deleted in the working tree (only the diff shows it)
        text = read_text(root, change["path"], max_bytes)
        if text is None:
            change.update(included=False, reason="unverified: could not be read as text")
            continue
        texts[change["path"]] = text
        target = out / "files" / change["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")

    included = [c for c in changes if c["included"]]
    tracked = [c for c in included if c["sources"] != ["untracked"]]
    pathspecs = sorted({p for c in tracked for p in (c["path"], c.get("old_path")) if p})
    sections = []
    for source in SOURCES:
        if pathspecs:
            text = diff_section(root, source, report["merge_base"], pathspecs)
            sections.append(f"# --- {source} ---\n{text}")
    for change in included:
        if change["sources"] == ["untracked"]:
            diff = new_file_diff(change["path"], texts[change["path"]])
            sections.append(f"# --- untracked ---\n{diff}")
    (out / "changes.diff").write_text("\n".join(sections), encoding="utf-8", newline="\n")

    for entry in contexts:
        text = None
        if entry["category"] == "safe" or (entry["category"] == "sensitive"
                                           and entry["path"] in approve):  # fmt: skip
            text = read_text(root, entry["path"], max_bytes)
        entry["included"] = text is not None
        if text is not None:
            target = out / "context" / entry["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="\n")

    excluded = [c for c in changes if not c["included"]]
    excluded += [{**e, "reason": f"context {e['category']}"} for e in contexts
                 if not e["included"]]  # fmt: skip
    packet = {
        "branch": report["branch"],
        "base": report["base"],
        "merge_base": report["merge_base"],
        "coverage": "incomplete" if excluded else "complete",
        "changes": changes,
        "context": contexts,
        "excluded": [c["path"] for c in excluded],
    }
    (out / "packet.json").write_text(json.dumps(packet, indent=2) + "\n", encoding="utf-8")
    (out / "PACKET.md").write_text(render(packet), encoding="utf-8", newline="\n")
    summary = {
        "decision": "incomplete" if excluded else "complete",
        "packet": (OUT_DIR / "PACKET.md").as_posix(),
        "included": [c["path"] for c in changes if c["included"]],
        "excluded": packet["excluded"],
    }
    return (EXIT_INCOMPLETE if excluded else EXIT_OK), summary


def render(packet: dict) -> str:
    rows = [
        "| Path | Old path | Sources | Statuses | Category | Included | Reason |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in packet["changes"]:
        rows.append(
            f"| `{c['path']}` | {('`' + c['old_path'] + '`') if c.get('old_path') else ''} "
            f"| {', '.join(c['sources'])} | {', '.join(c['statuses'])} | {c['category']} "
            f"| {'yes' if c['included'] else 'no'} | {c['reason']} |"
        )
    context = [
        f"- `{e['path']}`: {'included' if e['included'] else 'excluded'} ({e['category']})"
        for e in packet["context"]
    ] or ["- none"]
    excluded = [f"- `{p}`" for p in packet["excluded"]] or ["- none"]
    return "\n".join(
        [
            "# Review packet",
            "",
            f"- Branch: `{packet['branch']}`",
            f"- Base: `{packet['base']}` (merge base `{packet['merge_base']}`)",
            f"- Coverage: {packet['coverage']}",
            "",
            "## Reviewer rules",
            "",
            "- Read only files inside this packet directory: `changes.diff`, `files/`,",
            "  `context/`, and this manifest. Do not open repository paths directly.",
            "- Never read, search or ask for an excluded path.",
            "- If coverage is incomplete, your report must say `Coverage: incomplete`",
            "  and list every excluded path under `Not reviewed`.",
            "",
            "## Changes",
            "",
            *rows,
            "",
            "## Context files",
            "",
            *context,
            "",
            "## Excluded (not reviewed)",
            "",
            *excluded,
            "",
        ]
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="main")
    parser.add_argument("--approve", action="append", default=[])
    parser.add_argument("--context", action="append", default=[])
    parser.add_argument("--max-bytes", type=int, default=preflight.MAX_BYTES)
    args = parser.parse_args(argv)
    root = Path(preflight.git("rev-parse", "--show-toplevel", cwd=Path.cwd()).strip())
    code, summary = build(args.base, root, args.approve, args.context, args.max_bytes)
    print(json.dumps(summary, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
