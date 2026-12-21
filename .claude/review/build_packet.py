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

Paths given with `--context` and `--approve` must be repository-relative. They are
canonicalised before classification, so an alternate spelling such as `./x`, `a//x`,
backslashes or a different letter case cannot evade the sensitive patterns. Absolute
paths, drive letters, `..` and links or junctions in a path stop the build. Every
read and write is checked to stay inside the repository and the packet directory,
whose ancestors (`build/`, `build/review/`) must be real directories.

Exit codes: 0 packet complete, 3 packet written but incomplete (exclusions), 2 stop
(protected path, invalid refs, an `--approve` path that is not approvable, a
protected, missing or invalid context file, an unsafe output directory). Output:
JSON summary on stdout, never content.
"""

from __future__ import annotations

import argparse
import difflib
import importlib.util
import json
import os
import shutil
import stat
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


def is_real_dir(info: os.stat_result) -> bool:
    """A plain directory: not a symbolic link, junction or other reparse point."""
    return stat.S_ISDIR(info.st_mode) and not getattr(info, "st_reparse_tag", 0)


def path_parts(raw: str) -> list[str]:
    """Components of a repository-relative path; PacketError for anything else."""
    text = raw.replace("\\", "/")
    if not text or text.startswith("/") or ":" in text or "\0" in text:
        raise PacketError(f"not a repository-relative path: {raw!r}")
    parts = [part for part in text.split("/") if part not in ("", ".")]
    if not parts or ".." in parts:
        raise PacketError(f"not a repository-relative path: {raw!r}")
    return parts


def check_ancestors(base: Path, parts: list[str], raw: str) -> None:
    """Every directory between base and the last component is a real directory."""
    current = base
    for part in parts[:-1]:
        current = current / part
        try:
            info = os.lstat(current)
        except OSError:
            raise PacketError(f"path not found: {raw!r}") from None
        if not is_real_dir(info):
            raise PacketError(f"link, junction or non-directory in path: {raw!r}")


def canonical(root: Path, raw: str) -> str:
    """The on-disk spelling of an existing repository file, or PacketError.

    Each component must exist with exactly this name (no case folding), and no
    ancestor may be a link or junction, so the result is the path Git reports and
    the sensitive patterns see.
    """
    parts = path_parts(raw)
    check_ancestors(root, parts, raw)
    current = root
    for part in parts:
        try:
            names = os.listdir(current)
        except OSError:
            raise PacketError(f"path not found: {raw!r}") from None
        if part not in names:
            raise PacketError(f"path not found with this spelling: {raw!r}")
        current = current / part
    return "/".join(parts)


def normalise(raw: str) -> str:
    """Lexical form of an `--approve` path (it may name a deleted change)."""
    return "/".join(path_parts(raw))


def prepare_out(root: Path) -> Path:
    """Remove and recreate only the packet directory, after checking its ancestors."""
    current = root
    for part in OUT_DIR.parts:
        current = current / part
        try:
            info = os.lstat(current)
        except FileNotFoundError:
            continue
        if not is_real_dir(info):
            raise PacketError(f"unsafe output path (link, junction or file): {current}")
    out = root / OUT_DIR
    if out.exists():  # only the packet directory this script owns
        shutil.rmtree(out)
    (out / "files").mkdir(parents=True)
    return out


def write_inside(base: Path, path: str, text: str) -> None:
    """Write base/path, refusing anything that would land outside base.

    Directories are created one level at a time, and each is checked to be a real
    directory before the next is created, so nothing is ever created through a link.
    The final resolve() check is defence in depth.
    """
    parts = path_parts(path)
    base.mkdir(exist_ok=True)  # files/ or context/ inside the freshly created packet
    if not is_real_dir(os.lstat(base)):
        raise PacketError(f"unsafe output path (link, junction or file): {base}")
    current = base
    for part in parts[:-1]:
        current = current / part
        current.mkdir(exist_ok=True)
        if not is_real_dir(os.lstat(current)):
            raise PacketError(f"link, junction or non-directory in path: {path!r}")
    target = current / parts[-1]
    if not target.parent.resolve().is_relative_to(base.resolve()):
        raise PacketError(f"refusing to write outside the packet: {path!r}")
    target.write_text(text, encoding="utf-8", newline="\n")


def diff_section(root: Path, source: str, merge_base: str, paths: list[str]) -> str:
    args = [a.format(merge_base=merge_base) for a in SOURCES[source]]
    return preflight.git(
        "diff", *preflight.DIFF_SAFETY, "--no-color", *args, "--", *paths, cwd=root
    )


def read_text(root: Path, path: str, max_bytes: int) -> str | None:
    """Content of a regular text file within the limit, or None (never follows links)."""
    try:
        parts = path_parts(path)
        check_ancestors(root, parts, path)
    except PacketError:
        return None
    target = root.joinpath(*parts)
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


def classify_context(raw: str, root: Path, sensitive: list[str], max_bytes: int) -> dict:
    path = canonical(root, raw)  # classification always sees the canonical spelling
    entry = {"path": path, "sources": ["context"], "statuses": [], "modes": [], "blob_max": 0}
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
    sensitive = preflight.sensitive_patterns(preflight.ROOT)
    try:
        contexts = [classify_context(p, root, sensitive, max_bytes) for p in context]
        approve = [normalise(p) for p in approve]
    except PacketError as exc:
        return EXIT_STOP, {"decision": "stop", "error": str(exc)}
    # --approve may name an approvable change or a context file, after
    # canonicalisation; a context file is still included only if it classifies as
    # sensitive (text within the limit). Any other spelling is refused.
    context_paths = {e["path"] for e in contexts}
    unknown = sorted(set(approve) - set(report["approvable_paths"]) - context_paths)
    if unknown:
        return EXIT_STOP, {"decision": "stop", "error": f"not approvable: {unknown}"}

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

    try:
        return write_packet(root, report, changes, contexts, approve, max_bytes)
    except PacketError as exc:
        return EXIT_STOP, {"decision": "stop", "error": str(exc)}


def write_packet(
    root: Path,
    report: dict,
    changes: list[dict],
    contexts: list[dict],
    approve: list[str],
    max_bytes: int,
) -> tuple[int, dict]:
    out = prepare_out(root)
    texts: dict[str, str] = {}
    for change in changes:  # read and check content first; a failed read excludes the path
        if not change["included"] or not (root / change["path"]).exists():
            continue  # excluded, or deleted in the working tree (only the diff shows it)
        text = read_text(root, change["path"], max_bytes)
        if text is None:
            change.update(included=False, reason="unverified: could not be read as text")
            continue
        texts[change["path"]] = text
        write_inside(out / "files", change["path"], text)

    included = [c for c in changes if c["included"]]
    # A path can have several sources, e.g. staged for deletion and recreated
    # untracked (["staged", "untracked"]): every layer goes into the diff.
    tracked = [c for c in included if set(c["sources"]) - {"untracked"}]
    pathspecs = sorted({p for c in tracked for p in (c["path"], c.get("old_path")) if p})
    sections = []
    for source in SOURCES:
        if pathspecs:
            text = diff_section(root, source, report["merge_base"], pathspecs)
            sections.append(f"# --- {source} ---\n{text}")
    for change in included:
        if "untracked" in change["sources"] and change["path"] in texts:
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
            write_inside(out / "context", entry["path"], text)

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
