"""Tests for the scoped review packet builder (.claude/review/build_packet.py, M6).

Real temporary Git repositories with dummy files cover committed, staged, unstaged,
untracked, renamed and deleted changes, exclusions and the stop cases.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import ROOT

SCRIPT = ROOT / ".claude" / "review" / "build_packet.py"
GIT_ENV = {
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
}

spec = importlib.util.spec_from_file_location("build_packet", SCRIPT)
build_packet = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_packet)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(  # noqa: S603 - fixed argument list, no shell
        ["git", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args],  # noqa: S607 - git from PATH
        cwd=repo, capture_output=True, text=True, env={**os.environ, **GIT_ENV}, check=True,
    ).stdout  # fmt: skip


def write(repo: Path, path: str, content: str | bytes = "dummy\n") -> None:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        target.write_bytes(content)
    else:
        target.write_text(content, encoding="utf-8", newline="\n")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """feat/demo with committed, renamed, deleted, staged, unstaged and untracked changes."""
    root = tmp_path / "repo with spaces"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    write(root, ".gitignore", "build/\n.env\n")  # as in this repository
    for path in ("src.py", "rename_me.txt", "delete_me.txt", "tracked.txt"):
        write(root, path, f"{path} original\n")
    write(root, "specs/001-demo/spec.md", "# Spec 001\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")
    git(root, "switch", "-q", "-c", "feat/demo")
    write(root, "src.py", "x = 2  # committed change\n")
    git(root, "mv", "rename_me.txt", "renamed.txt")
    git(root, "rm", "-q", "delete_me.txt")
    git(root, "commit", "-q", "-m", "change")
    write(root, "staged.py", "y = 1  # staged\n")
    git(root, "add", "staged.py")
    write(root, "tracked.txt", "unstaged change\n")
    write(root, "new.py", "z = 1  # untracked\n")
    return root


def read_packet(repo: Path) -> tuple[dict, str, str]:
    out = repo / "build" / "review" / "packet"
    packet = json.loads((out / "packet.json").read_text(encoding="utf-8"))
    return (
        packet,
        (out / "changes.diff").read_text(encoding="utf-8"),
        (out / "PACKET.md").read_text(encoding="utf-8"),
    )


def by_path(packet: dict) -> dict[str, dict]:
    return {c["path"]: c for c in packet["changes"]}


def test_every_kind_of_change_is_in_the_packet(repo: Path) -> None:
    code, summary = build_packet.build("main", repo, [], [])
    packet, diff, manifest = read_packet(repo)
    changes = by_path(packet)
    assert code == 0, summary
    assert packet["coverage"] == "complete" and packet["excluded"] == []
    assert set(changes) == {"src.py", "renamed.txt", "delete_me.txt", "staged.py",
                            "tracked.txt", "new.py"}  # fmt: skip
    assert all(c["included"] for c in changes.values())
    assert changes["renamed.txt"]["old_path"] == "rename_me.txt"
    assert "rename from rename_me.txt" in diff and "rename to renamed.txt" in diff
    assert "deleted file mode" in diff and "-delete_me.txt original" in diff
    assert "+x = 2  # committed change" in diff
    assert "+y = 1  # staged" in diff
    assert "+unstaged change" in diff
    assert "+z = 1  # untracked" in diff
    files = repo / "build" / "review" / "packet" / "files"
    assert (files / "new.py").read_text(encoding="utf-8") == "z = 1  # untracked\n"
    assert not (files / "delete_me.txt").exists()
    assert "- Coverage: complete" in manifest
    assert "Read only files inside this packet directory" in manifest


def test_excluded_changes_are_listed_and_never_copied(repo: Path) -> None:
    write(repo, "assets/blob.dat", b"head\x00binary-marker-DUMMY")
    write(repo, "pyproject.toml", "sensitive-marker = 1\n")
    write(repo, "big.txt", "large-marker " * 200)
    code, summary = build_packet.build("main", repo, [], [], max_bytes=1024)
    packet, _diff, manifest = read_packet(repo)
    changes = by_path(packet)
    assert code == 3
    assert packet["coverage"] == "incomplete"
    assert set(packet["excluded"]) == {"assets/blob.dat", "pyproject.toml", "big.txt"}
    assert changes["pyproject.toml"]["reason"].startswith("sensitive")
    assert changes["assets/blob.dat"]["reason"].startswith("binary")
    assert changes["big.txt"]["reason"].startswith("large")
    packet_text = "".join(
        p.read_text(encoding="utf-8", errors="replace")
        for p in (repo / "build" / "review" / "packet").rglob("*")
        if p.is_file() and p.name not in ("packet.json", "PACKET.md")
    )
    for marker in ("binary-marker-DUMMY", "sensitive-marker", "large-marker"):
        assert marker not in packet_text
    assert "- Coverage: incomplete" in manifest
    assert "`pyproject.toml`" in manifest.split("## Excluded (not reviewed)")[1]
    assert summary["excluded"] == packet["excluded"]


def test_approved_sensitive_path_is_included(repo: Path) -> None:
    write(repo, "pyproject.toml", "approved = 1\n")
    code, _summary = build_packet.build("main", repo, ["pyproject.toml"], [])
    packet, diff, _manifest = read_packet(repo)
    assert code == 0
    assert by_path(packet)["pyproject.toml"]["reason"] == "approved sensitive path"
    assert "+approved = 1" in diff


def test_approval_cannot_include_binary_or_large(repo: Path) -> None:
    write(repo, ".github/logo.dat", b"\x00\x01binary")
    code, summary = build_packet.build("main", repo, [".github/logo.dat"], [])
    assert code == 2
    assert "not approvable" in summary["error"]
    assert not (repo / "build" / "review" / "packet").exists()


@pytest.mark.parametrize(
    "path", ["notes/.aws/credentials", "deploy/secrets/token.txt", "keys/server.pem"]
)
def test_protected_change_stops_without_writing(repo: Path, path: str) -> None:
    write(repo, path, "DUMMY_SECRET_MARKER\n")
    code, summary = build_packet.build("main", repo, [], [])
    assert code == 2
    assert path in summary["protected"]
    assert not (repo / "build" / "review" / "packet").exists()
    assert "DUMMY_SECRET_MARKER" not in json.dumps(summary)


def test_context_files_are_classified(repo: Path) -> None:
    code, _summary = build_packet.build("main", repo, [], ["specs/001-demo/spec.md"])
    packet, _diff, _manifest = read_packet(repo)
    assert code == 0
    context = repo / "build" / "review" / "packet" / "context" / "specs" / "001-demo" / "spec.md"
    assert context.read_text(encoding="utf-8") == "# Spec 001\n"
    assert packet["context"][0]["included"] is True


@pytest.mark.parametrize(
    ("context", "message"),
    [(".env", "protected"), ("missing.md", "not found")],
)
def test_bad_context_stops(repo: Path, context: str, message: str) -> None:
    if context == ".env":
        write(repo, ".env", "DUMMY\n")
        git(repo, "add", "-f", ".env")
        git(repo, "commit", "-q", "-m", "dummy env")
        git(repo, "rm", "-q", "--cached", ".env")
        git(repo, "commit", "-q", "-m", "untrack")
    code, summary = build_packet.build("main", repo, [], [context])
    assert code == 2
    assert message in summary["error"]


def test_unapproved_sensitive_context_is_excluded(repo: Path) -> None:
    write(repo, "pyproject.toml", "x = 1\n")
    git(repo, "add", "pyproject.toml")
    git(repo, "commit", "-q", "-m", "sensitive change")
    code, _summary = build_packet.build("main", repo, [], ["pyproject.toml"])
    packet, _diff, _manifest = read_packet(repo)
    assert code == 3
    assert packet["coverage"] == "incomplete"
    assert "pyproject.toml" in packet["excluded"]
    assert not (repo / "build" / "review" / "packet" / "context" / "pyproject.toml").exists()


def test_rebuild_replaces_only_the_packet(repo: Path) -> None:
    keep = repo / "build" / "review" / "keep.txt"
    write(repo, "build/review/packet/stale.txt", "stale\n")
    write(repo, "build/review/keep.txt", "keep\n")
    build_packet.build("main", repo, [], [])
    assert not (repo / "build" / "review" / "packet" / "stale.txt").exists()
    assert keep.exists()


def test_packet_never_contains_excluded_paths_in_diff(repo: Path) -> None:
    write(repo, "pyproject.toml", "sensitive-marker = 1\n")
    git(repo, "add", "pyproject.toml")
    git(repo, "commit", "-q", "-m", "sensitive change")
    _code, _summary = build_packet.build("main", repo, [], [])
    _packet, diff, _manifest = read_packet(repo)
    assert "pyproject.toml" not in diff
    assert "sensitive-marker" not in diff


def test_script_end_to_end(repo: Path) -> None:
    write(repo, "pyproject.toml", "x = 1\n")
    result = subprocess.run(  # noqa: S603 - fixed argument list, no shell
        [sys.executable, "-I", str(SCRIPT), "--base", "main"],
        cwd=repo, capture_output=True, text=True, check=False,
    )  # fmt: skip
    assert result.returncode == 3, result.stderr
    summary = json.loads(result.stdout)
    assert summary["decision"] == "incomplete"
    assert summary["excluded"] == ["pyproject.toml"]


def test_approved_sensitive_context_is_included(repo: Path) -> None:
    write(repo, "docs/security-model.md", "# Security model\n")
    git(repo, "add", "docs/security-model.md")
    git(repo, "commit", "-q", "-m", "context file")
    git(repo, "switch", "-q", "main")
    git(repo, "merge", "-q", "--ff-only", "feat/demo")
    git(repo, "switch", "-q", "-c", "feat/next")
    write(repo, "next.py", "n = 1\n")
    context = ["docs/security-model.md"]
    code, _summary = build_packet.build("main", repo, [], context)
    assert code == 3  # sensitive context without approval is excluded
    code, _summary = build_packet.build("main", repo, context, context)
    packet, _diff, _manifest = read_packet(repo)
    assert code == 0, packet["excluded"]
    assert packet["context"][0]["included"] is True


def test_approval_of_a_binary_context_file_does_not_include_it(repo: Path) -> None:
    write(repo, "docs/diagram.dat", b"\x00\x01")
    code, _summary = build_packet.build("main", repo, ["docs/diagram.dat"], ["docs/diagram.dat"])
    packet, _diff, _manifest = read_packet(repo)
    assert code == 3
    assert "docs/diagram.dat" in packet["excluded"]
    change = by_path(packet)["docs/diagram.dat"]
    assert change["included"] is False and change["reason"].startswith("binary")
    assert not (repo / "build" / "review" / "packet" / "context" / "docs" / "diagram.dat").exists()


# --- PR #8 review: path canonicalisation and containment ----------------------------------


def make_dir_link(link: Path, target: Path) -> None:
    """A directory symlink, or a junction on Windows without symlink rights."""
    try:
        os.symlink(target, link, target_is_directory=True)
    except OSError:
        if sys.platform != "win32":
            pytest.skip("cannot create a directory symlink here")
        import _winapi  # Windows only

        _winapi.CreateJunction(str(target), str(link))


def outside_file(tmp_path: Path) -> tuple[Path, bytes]:
    """A dummy file outside the repository, with CRLF line endings."""
    target = tmp_path / "outside" / "dummy.txt"
    target.parent.mkdir()
    content = b"outside dummy\r\nsecond line\r\n"
    target.write_bytes(content)
    return target, content


@pytest.mark.parametrize(
    "spelling",
    ["./pyproject.toml", ".//pyproject.toml", "././pyproject.toml"],
)
def test_alternate_spellings_of_a_sensitive_context_are_canonical(
    repo: Path, spelling: str
) -> None:
    write(repo, "pyproject.toml", "x = 1\n")
    git(repo, "add", "pyproject.toml")
    git(repo, "commit", "-q", "-m", "sensitive file")
    code, _summary = build_packet.build("main", repo, [], [spelling])
    packet, _diff, _manifest = read_packet(repo)
    assert code == 3, "an alternate spelling must not be classified safe"
    assert packet["context"][0]["path"] == "pyproject.toml"
    assert packet["context"][0]["category"] == "sensitive"
    assert packet["context"][0]["included"] is False
    assert not (repo / "build" / "review" / "packet" / "context").exists()
    code, _summary = build_packet.build("main", repo, [spelling], [spelling])
    packet, _diff, _manifest = read_packet(repo)
    assert code == 0 and packet["context"][0]["included"] is True


@pytest.mark.parametrize("spelling", ["docs\\security-model.md", "docs//./security-model.md"])
def test_separator_variants_of_a_sensitive_context_are_canonical(repo: Path, spelling: str) -> None:
    write(repo, "docs/security-model.md", "# Security model\n")
    code, _summary = build_packet.build("main", repo, [], [spelling])
    packet, _diff, _manifest = read_packet(repo)
    assert code == 3
    assert packet["context"][0]["path"] == "docs/security-model.md"
    assert packet["context"][0]["category"] == "sensitive"


def test_a_different_letter_case_stops(repo: Path) -> None:
    write(repo, "pyproject.toml", "x = 1\n")
    code, summary = build_packet.build("main", repo, [], ["PYPROJECT.toml"])
    assert code == 2
    assert "not found" in summary["error"]
    code, summary = build_packet.build("main", repo, ["PYPROJECT.toml"], ["pyproject.toml"])
    assert code == 2
    assert "not approvable" in summary["error"]


@pytest.mark.parametrize("option", ["context", "approve"])
def test_paths_outside_the_repository_stop_and_stay_unchanged(
    repo: Path, tmp_path: Path, option: str
) -> None:
    target, content = outside_file(tmp_path)
    before = os.stat(target).st_mtime_ns
    candidates = [
        str(target),
        target.as_posix(),
        "../outside/dummy.txt",
        "src.py/../../outside/dummy.txt",
        "C:/outside/dummy.txt",
        "C:outside/dummy.txt",
        "\\\\server\\share\\dummy.txt",
        "src.py:stream",
        "",
    ]
    for candidate in candidates:
        args = ([], [candidate]) if option == "context" else ([candidate], [])
        code, summary = build_packet.build("main", repo, *args)
        assert code == 2, candidate
        assert summary["decision"] == "stop", candidate
    assert target.read_bytes() == content  # CRLF kept: never rewritten
    assert os.stat(target).st_mtime_ns == before
    assert not (repo / "build" / "review" / "packet").exists()


def test_link_or_junction_ancestor_in_a_context_path_stops(repo: Path, tmp_path: Path) -> None:
    target, content = outside_file(tmp_path)
    make_dir_link(repo / "linked", target.parent)
    code, summary = build_packet.build("main", repo, [], ["linked/dummy.txt"])
    assert code == 2
    assert "link" in summary["error"]
    assert target.read_bytes() == content


@pytest.mark.parametrize("ancestor", ["build", "build/review", "build/review/packet"])
def test_linked_output_ancestor_stops_before_cleanup(
    repo: Path, tmp_path: Path, ancestor: str
) -> None:
    outside = tmp_path / "elsewhere"
    (outside / "review" / "packet").mkdir(parents=True)
    sentinel = outside / "review" / "packet" / "keep.txt"
    sentinel.write_bytes(b"keep\r\n")
    link = repo / ancestor
    link.parent.mkdir(parents=True, exist_ok=True)
    make_dir_link(link, outside if ancestor == "build" else outside / "review")
    code, summary = build_packet.build("main", repo, [], [])
    assert code == 2
    assert "unsafe output path" in summary["error"]
    assert sentinel.read_bytes() == b"keep\r\n"
    assert (outside / "review" / "packet").is_dir()


def test_output_ancestor_that_is_a_file_stops(repo: Path) -> None:
    write(repo, "build", "not a directory\n")
    code, summary = build_packet.build("main", repo, [], [])
    assert code == 2
    assert "unsafe output path" in summary["error"]
    assert (repo / "build").read_text(encoding="utf-8") == "not a directory\n"


def test_write_inside_refuses_escapes(tmp_path: Path) -> None:
    base = tmp_path / "packet"
    base.mkdir()
    for bad in ("../escape.txt", "/abs.txt", "C:/abs.txt", "a/../../escape.txt"):
        with pytest.raises(build_packet.PacketError):
            build_packet.write_inside(base, bad, "x")
    assert not (tmp_path / "escape.txt").exists()
    build_packet.write_inside(base, "a/b.txt", "ok\n")
    assert (base / "a" / "b.txt").read_text(encoding="utf-8") == "ok\n"


def test_write_inside_refuses_a_linked_subdirectory(tmp_path: Path) -> None:
    base = tmp_path / "packet"
    base.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    make_dir_link(base / "sub", outside)
    for path in ("sub/file.txt", "sub/nested/file.txt"):
        with pytest.raises(build_packet.PacketError):
            build_packet.write_inside(base, path, "x")
    assert list(outside.iterdir()) == []  # nothing created through the link


def test_read_text_refuses_link_ancestors_and_bad_paths(repo: Path, tmp_path: Path) -> None:
    target, _content = outside_file(tmp_path)
    make_dir_link(repo / "linked", target.parent)
    assert build_packet.read_text(repo, "linked/dummy.txt", 1000) is None
    assert build_packet.read_text(repo, "../outside/dummy.txt", 1000) is None
    assert build_packet.read_text(repo, "src.py", 1000) == "x = 2  # committed change\n"


# --- PR #8 review: a path with several source layers ---------------------------------------


def test_staged_deletion_recreated_untracked_has_both_layers(repo: Path) -> None:
    git(repo, "rm", "-q", "-f", "tracked.txt")  # staged deletion
    write(repo, "tracked.txt", "recreated content\n")  # recreated, untracked
    code, summary = build_packet.build("main", repo, [], [])
    packet, diff, _manifest = read_packet(repo)
    change = by_path(packet)["tracked.txt"]
    assert code == 0, summary
    assert {"staged", "untracked"} <= set(change["sources"]), change
    assert change["included"] is True
    staged = diff.split("# --- staged ---", 1)[1].split("# --- unstaged ---", 1)[0]
    assert "deleted file mode" in staged and "a/tracked.txt" in staged
    untracked = [s for s in diff.split("# --- untracked ---")[1:] if "b/tracked.txt" in s]
    assert untracked and "+recreated content" in untracked[0]
    copied = repo / "build" / "review" / "packet" / "files" / "tracked.txt"
    assert copied.read_text(encoding="utf-8") == "recreated content\n"
