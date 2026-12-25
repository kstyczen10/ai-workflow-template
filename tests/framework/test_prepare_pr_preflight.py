"""Tests for the prepare-pr metadata-only preflight (.claude/skills/prepare-pr/preflight.py).

Real temporary Git repositories with dummy files cover committed, staged, unstaged,
untracked and renamed changes. The safety tests record every subprocess and file
open to prove that only Git metadata commands run and no changed file is read.
"""

from __future__ import annotations

import builtins
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import ROOT

SKILL_DIR = ROOT / ".claude" / "skills" / "prepare-pr"
SCRIPT = SKILL_DIR / "preflight.py"
GIT_ENV = {
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
}

spec = importlib.util.spec_from_file_location("preflight", SCRIPT)
preflight = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preflight)


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(  # noqa: S603 - fixed argument list, no shell
        ["git", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args],  # noqa: S607 - git from PATH
        cwd=repo,
        capture_output=True,
        text=True,
        env={**os.environ, **GIT_ENV},
        check=True,
    )
    return result.stdout


def write(repo: Path, path: str, content: str | bytes = "dummy\n") -> None:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        target.write_bytes(content)
    else:
        target.write_text(content, encoding="utf-8", newline="\n")


@pytest.fixture(scope="module")
def template_repo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A repository on feat/demo with one change of every kind, all safe (built once)."""
    root = tmp_path_factory.mktemp("template") / "repo with spaces"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    for path in ("README.md", "src.py", "rename_me.txt", "tracked.txt"):
        write(root, path, f"{path}\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")
    git(root, "switch", "-q", "-c", "feat/demo")
    write(root, "src.py", "x = 2\n")
    git(root, "mv", "rename_me.txt", "renamed.txt")
    write(root, "docs/added.md", "# added\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "change")
    write(root, "staged.py", "y = 1\n")
    git(root, "add", "staged.py")
    write(root, "tracked.txt", "unstaged change\n")
    write(root, "new.py", "z = 1\n")
    return root


@pytest.fixture
def repo(template_repo: Path, tmp_path: Path) -> Path:
    """A private copy of the template repository for tests that change it."""
    root = tmp_path / "repo with spaces"
    shutil.copytree(template_repo, root)
    return root


def by_path(report: dict) -> dict[str, dict]:
    return {entry["path"]: entry for entry in report["changes"]}


# --- classification ---------------------------------------------------------------


def test_every_kind_of_change_is_listed_and_safe(repo: Path) -> None:
    code, report = preflight.preflight("main", repo)
    changes = by_path(report)
    assert code == 0, report
    assert report["decision"] == "safe"
    assert changes["src.py"]["sources"] == ["committed"]
    assert changes["renamed.txt"]["old_path"] == "rename_me.txt"
    assert changes["docs/added.md"]["sources"] == ["committed"]
    assert changes["staged.py"]["sources"] == ["staged"]
    assert changes["tracked.txt"]["sources"] == ["unstaged"]
    assert changes["new.py"]["sources"] == ["untracked"]
    assert set(report["safe_paths"]) == set(changes)
    assert report["branch"] == "feat/demo"


@pytest.mark.parametrize(
    ("how", "path"),
    [
        ("untracked", ".env"),
        ("untracked", "config/.env.production"),
        ("staged", "keys/server.pem"),
        ("committed", "home/.config/gh/hosts.yml"),
        ("committed", "deploy/secrets/token.txt"),
        ("unstaged", "notes/.aws/credentials"),
        ("untracked", "ssh/.ssh/id_ed25519"),
        ("untracked", "certs/client.KEY"),
    ],
)
def test_protected_path_stops(repo: Path, how: str, path: str) -> None:
    if how == "unstaged":
        write(repo, path)
        git(repo, "add", path)
        git(repo, "commit", "-q", "-m", "tracked dummy")
        write(repo, path, "changed dummy\n")
    else:
        write(repo, path)
        if how in ("staged", "committed"):
            git(repo, "add", path)
        if how == "committed":
            git(repo, "commit", "-q", "-m", "dummy")
    code, report = preflight.preflight("main", repo)
    assert code == 2
    assert report["decision"] == "stop"
    assert by_path(report)[path]["category"] == "protected"
    assert path not in report["safe_paths"]


def test_rename_from_protected_path_stops(repo: Path) -> None:
    write(repo, "private/.ssh/config", "dummy\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "dummy")
    git(repo, "mv", "private/.ssh/config", "public_config.txt")
    code, report = preflight.preflight("main", repo)
    entry = by_path(report)["public_config.txt"]
    assert code == 2
    assert entry["old_path"] == "private/.ssh/config"
    assert entry["category"] == "protected"


@pytest.mark.parametrize(
    "path",
    [
        ".claude/settings.json",
        ".claude/skills/demo/SKILL.md",
        ".github/workflows/ci.yml",
        "pyproject.toml",
        "uv.lock",
        "AGENTS.md",
        "CLAUDE.md",
        ".pre-commit-config.yaml",
        ".gitignore",
        "docs/security-model.md",
    ],
)
def test_sensitive_configuration_needs_human_decision(repo: Path, path: str) -> None:
    write(repo, path, "dummy\n")
    code, report = preflight.preflight("main", repo)
    assert code == 3
    assert report["decision"] == "ask-human"
    assert by_path(report)[path]["category"] == "sensitive"


def test_binary_and_large_files_are_not_safe(repo: Path) -> None:
    write(repo, "image.bin", b"\x00\x01\x02binary")
    git(repo, "add", "image.bin")
    write(repo, "big.txt", "a" * 2048)
    code, report = preflight.preflight("main", repo, max_bytes=1024)
    changes = by_path(report)
    assert code == 3
    assert changes["image.bin"]["category"] == "binary"
    assert changes["big.txt"]["category"] == "large"
    assert "image.bin" not in report["safe_paths"]


def test_protected_wins_over_other_categories(repo: Path) -> None:
    write(repo, "pyproject.toml", "dummy\n")
    write(repo, ".env", "DUMMY=1\n")
    code, _report = preflight.preflight("main", repo)
    assert code == 2


# --- refs and branch --------------------------------------------------------------


def test_detached_head_stops(repo: Path) -> None:
    git(repo, "switch", "-q", "--detach", "HEAD")
    code, report = preflight.preflight("main", repo)
    assert code == 2
    assert "detached" in report["error"]


@pytest.mark.parametrize("branch", ["main", "experiment"])
def test_wrong_current_branch_stops(repo: Path, branch: str) -> None:
    if branch == "main":
        git(repo, "stash", "-q", "--include-untracked")
        git(repo, "switch", "-q", "main")
    else:
        git(repo, "switch", "-q", "-c", branch)
    code, report = preflight.preflight("main", repo)
    assert code == 2
    assert branch in report["error"]


@pytest.mark.parametrize(
    "base",
    ["", "--upload-pack=x", "-main", "main..feat", "../main", "main/", "a b", "x.lock", "nope"],
)
def test_invalid_base_stops(template_repo: Path, base: str) -> None:
    code, report = preflight.preflight(base, template_repo)
    assert code == 2
    assert report["decision"] == "stop"


def test_base_equal_to_current_branch_stops(repo: Path) -> None:
    code, _report = preflight.preflight("feat/demo", repo)
    assert code == 2


# --- safety: only metadata, no file content ---------------------------------------


def test_only_metadata_commands_and_bounded_probe(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write(repo, ".env", "DUMMY_VALUE=not-a-secret\n")
    write(repo, "notes.txt", "dummy content\n")
    commands: list[list[str]] = []
    opened: list[str] = []
    raw_opened: list[tuple[str, int]] = []
    reads: list[int] = []
    real = (subprocess.run, builtins.open, io.open, os.open, os.read)

    def record_run(args, *rest, **kwargs):
        commands.append(list(args))
        return real[0](args, *rest, **kwargs)

    def record_open(file, *rest, **kwargs):
        if not isinstance(file, int):  # file descriptors come from subprocess pipes
            opened.append(os.fspath(file))
        return real[1](file, *rest, **kwargs)

    def record_io_open(file, *rest, **kwargs):
        if not isinstance(file, int):
            opened.append(os.fspath(file))
        return real[2](file, *rest, **kwargs)

    probe_descriptors: set[int] = set()

    def record_os_open(file, flags, *rest, **kwargs):
        raw_opened.append((os.fspath(file), flags))
        descriptor = real[3](file, flags, *rest, **kwargs)
        probe_descriptors.add(descriptor)
        return descriptor

    def record_os_read(descriptor, size):
        if descriptor in probe_descriptors:  # subprocess pipes also use os.read on POSIX
            reads.append(size)
        return real[4](descriptor, size)

    monkeypatch.setattr(preflight.subprocess, "run", record_run)
    monkeypatch.setattr(builtins, "open", record_open)
    monkeypatch.setattr(io, "open", record_io_open)
    monkeypatch.setattr(preflight.os, "open", record_os_open)
    monkeypatch.setattr(preflight.os, "read", record_os_read)
    code, report = preflight.preflight("main", repo)
    monkeypatch.undo()

    assert code == 2
    assert commands, "the preflight must use git"
    for command in commands:
        assert command[:3] == ["git", "--no-pager", "--literal-pathspecs"], command
        sub = command[5]
        assert sub in {"symbolic-ref", "rev-parse", "merge-base", "diff", "ls-files", "cat-file"}
        if sub == "diff":
            assert {"--raw", "--numstat"} & set(command), command
            assert {"--no-ext-diff", "--no-textconv"} <= set(command), command
        if sub == "cat-file":
            assert command[6].startswith("--batch-check="), command
    repo_text = os.path.normcase(str(repo))
    assert not [p for p in opened if os.path.normcase(p).startswith(repo_text)], opened
    # The only content access is the bounded, read-only probe of non-protected files.
    probed = {Path(path).relative_to(repo).as_posix() for path, _flags in raw_opened}
    protected = {e["path"] for e in report["changes"] if e["category"] == "protected"}
    assert ".env" in protected
    assert probed and not probed & protected, probed
    write_flags = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
    assert all(flags & write_flags == 0 for _path, flags in raw_opened)
    assert reads and all(size <= preflight.PROBE_BYTES for size in reads)
    assert "DUMMY_VALUE" not in json.dumps(report)


def test_git_helper_refuses_content_commands(repo: Path) -> None:
    for command in (
        ("show", "HEAD"),
        ("cat-file", "-p", "HEAD"),
        ("cat-file", "--batch"),
        ("cat-file", "blob", "HEAD:src.py"),
        ("log", "-p"),
    ):
        with pytest.raises(preflight.PreflightError):
            preflight.git(*command, cwd=repo)


def test_script_end_to_end(repo: Path) -> None:
    write(repo, ".env", "DUMMY_VALUE=not-a-secret\n")
    result = subprocess.run(  # noqa: S603 - fixed argument list, no shell
        [sys.executable, "-I", str(SCRIPT), "--base", "main"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    report = json.loads(result.stdout)
    assert result.returncode == 2
    assert report["decision"] == "stop"
    assert "DUMMY_VALUE" not in result.stdout


def test_script_end_to_end_safe(repo: Path) -> None:
    result = subprocess.run(  # noqa: S603 - fixed argument list, no shell
        [sys.executable, "-I", str(SCRIPT)],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout)["decision"] == "safe"


# --- the skill runs the preflight first and reads only limited content ------------


SKILL_TEXT = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
CODE_SPANS = re.findall(r"`([^`\n]+)`", SKILL_TEXT)


def position(text: str) -> int:
    index = SKILL_TEXT.find(text)
    assert index >= 0, text
    return index


def test_preflight_runs_before_any_content_access() -> None:
    preflight_step = position("uv run --locked python -I .claude/skills/prepare-pr/preflight.py")
    decision_step = position("## 2. Decide before reading")
    content_markers = [
        "git --literal-pathspecs diff --no-ext-diff --no-textconv <merge_base> HEAD --",
        "the Read tool for untracked",
    ]
    for marker in content_markers:
        assert preflight_step < decision_step < position(marker), marker
    assert position("## 1. Preflight with metadata-only output") < preflight_step


def test_every_diff_in_the_skill_is_metadata_or_path_limited() -> None:
    diffs = [span for span in CODE_SPANS if re.match(r"git (--\S+ )*diff", span)]
    assert len(diffs) == 3
    for span in diffs:
        assert span.startswith("git --literal-pathspecs diff "), span
        assert "--no-ext-diff --no-textconv" in span, span
        assert span.rstrip().endswith("-- <paths>"), span
    for forbidden in ("git show", "git log -p", "git cat-file", "...HEAD"):
        assert forbidden not in SKILL_TEXT, forbidden


def test_skill_lists_every_protected_kind() -> None:
    for name in (".config/gh", ".ssh", ".aws", "secrets/", ".env", "*.pem", "*.key", ".git/"):
        assert name in SKILL_TEXT, name


def test_skill_stops_without_fallback_and_redacts() -> None:
    for phrase in (
        "Do not fall back",
        "Do not read them",
        "Never put secret values into the draft or the chat",
        "Never read a path from `never_read`",
    ):
        assert phrase in SKILL_TEXT, phrase


@pytest.mark.parametrize("base", ["--upload-pack=x", "-main", "main..feat", "../main", "a b", ""])
def test_invalid_base_is_rejected_before_any_git_command(
    template_repo: Path, base: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def no_git(*_args, **_kwargs):
        raise AssertionError("git must not run for an invalid base name")

    monkeypatch.setattr(preflight, "git", no_git)
    code, report = preflight.preflight(base, template_repo)
    assert code == 2
    assert "invalid base branch name" in report["error"]


# --- PR #7 second review: binary, special and oversized files are never readable ---


def test_untracked_binary_is_not_safe(repo: Path) -> None:
    write(repo, "assets/blob.dat", b"text-looking start\x00binary tail")
    code, report = preflight.preflight("main", repo)
    entry = by_path(report)["assets/blob.dat"]
    assert code == 3
    assert entry["category"] == "binary"
    assert "assets/blob.dat" in report["never_read"]


def test_untracked_symlink_to_regular_file_is_special(repo: Path) -> None:
    write(repo, "target.txt", "dummy\n")
    git(repo, "add", "target.txt")
    try:
        os.symlink(repo / "target.txt", repo / "link.txt")
    except (OSError, NotImplementedError) as exc:  # Windows without symlink rights
        pytest.skip(f"cannot create a symbolic link here: {exc}")
    code, report = preflight.preflight("main", repo)
    assert code == 3
    assert by_path(report)["link.txt"]["category"] == "special"
    assert by_path(report)["target.txt"]["category"] == "safe"


def test_symlink_in_the_index_is_special(repo: Path) -> None:
    """A link recorded in Git (mode 120000) is special even without a link on disk."""
    blob = subprocess.run(
        ["git", "hash-object", "-w", "--stdin"],  # noqa: S607 - git from PATH
        cwd=repo, input="target.txt", capture_output=True, text=True, check=True,
    ).stdout.strip()  # fmt: skip
    git(repo, "update-index", "--add", "--cacheinfo", f"120000,{blob},indexed-link")
    code, report = preflight.preflight("main", repo)
    assert code == 3
    assert by_path(report)["indexed-link"]["category"] == "special"


@pytest.mark.parametrize(
    ("path", "content", "category"),
    [
        (".github/workflows/big.yml", "a" * 2048, "large"),
        ("pyproject.toml", "a" * 2048, "large"),
        (".github/logo.dat", b"\x89PNG\x00\x00dummy", "binary"),
        (".claude/settings.local.json", b"{\x00}", "binary"),
    ],
)
def test_sensitive_approval_cannot_unlock_large_or_binary(
    repo: Path, path: str, content: str | bytes, category: str
) -> None:
    write(repo, path, content)
    code, report = preflight.preflight("main", repo, max_bytes=1024)
    entry = by_path(report)[path]
    assert code == 3
    assert entry["category"] == category
    assert entry["sensitive"] is True
    assert path not in report["approvable_paths"]
    assert path in report["never_read"]


def test_sensitive_text_within_limit_is_approvable(repo: Path) -> None:
    write(repo, "pyproject.toml", "dummy = 1\n")
    _code, report = preflight.preflight("main", repo, max_bytes=1024)
    assert report["approvable_paths"] == ["pyproject.toml"]
    assert by_path(report)["pyproject.toml"]["category"] == "sensitive"


def test_large_blob_in_history_is_large_even_if_worktree_is_small(repo: Path) -> None:
    write(repo, "data.txt", "a" * 4096)
    git(repo, "add", "data.txt")
    git(repo, "commit", "-q", "-m", "big")
    write(repo, "data.txt", "small\n")  # unstaged shrink
    write(repo, "gone.txt", "b" * 4096)
    git(repo, "add", "gone.txt")
    (repo / "gone.txt").unlink()  # staged blob only, deleted in the working tree
    _code, report = preflight.preflight("main", repo, max_bytes=1024)
    assert by_path(report)["data.txt"]["category"] == "large"
    assert by_path(report)["gone.txt"]["category"] == "large"


def test_textconv_and_external_diff_drivers_never_run(repo: Path) -> None:
    """A repository diff driver must not run: --no-textconv and --no-ext-diff."""
    marker = repo / "DRIVER_RAN"
    script = 'touch "$(git rev-parse --show-toplevel)/DRIVER_RAN"; cat "$1"'
    config = repo / ".git" / "config"
    config.write_text(
        config.read_text(encoding="utf-8")
        + f"[diff \"evil\"]\n\ttextconv = sh -c '{script}' -\n"
        + "[diff]\n\texternal = sh -c 'touch DRIVER_RAN'\n",
        encoding="utf-8",
    )
    write(repo, ".gitattributes", "*.txt diff=evil\n*.py diff=evil\n")
    git(repo, "add", ".gitattributes")
    git(repo, "commit", "-q", "-m", "attributes")
    write(repo, "tracked.txt", "changed again\n")
    preflight.preflight("main", repo)
    assert not marker.exists()


def test_probe_failure_is_unverified_not_safe(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_args, **_kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(preflight.os, "open", refuse)
    code, report = preflight.preflight("main", repo)
    assert code == 3
    assert by_path(report)["new.py"]["category"] == "unverified"
    assert "new.py" in report["never_read"]


def test_probe_rejects_a_file_swapped_after_lstat(tmp_path: Path) -> None:
    first, second = tmp_path / "first.txt", tmp_path / "second.txt"
    first.write_text("one\n", encoding="utf-8")
    second.write_text("two\n", encoding="utf-8")
    assert preflight.probe_binary(first, os.lstat(second)) is None
    assert preflight.probe_binary(first, os.lstat(first)) is False


def test_skill_reads_only_safe_or_approved_text() -> None:
    for phrase in (
        "`approvable_paths`",
        "`never_read`",
        "Never read a path from `never_read`, even if the human approves",
    ):
        assert phrase in " ".join(SKILL_TEXT.split()), phrase


def test_probe_never_reads_through_a_link(tmp_path: Path) -> None:
    target = tmp_path / "target.txt"
    target.write_text("dummy\n", encoding="utf-8")
    try:
        os.symlink(target, tmp_path / "link.txt")
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"cannot create a symbolic link here: {exc}")
    link = tmp_path / "link.txt"
    assert preflight.probe_binary(link, os.lstat(link)) is None
