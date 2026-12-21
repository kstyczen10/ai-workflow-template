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
        ["git", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args],  # noqa: S607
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


def test_only_metadata_commands_and_no_file_reads(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write(repo, ".env", "DUMMY_VALUE=not-a-secret\n")
    write(repo, "notes.txt", "dummy content\n")
    commands: list[list[str]] = []
    opened: list[str] = []
    real_run, real_open, real_io_open = subprocess.run, builtins.open, io.open

    def record_run(args, *rest, **kwargs):
        commands.append(list(args))
        return real_run(args, *rest, **kwargs)

    def record_open(file, *rest, **kwargs):
        if not isinstance(file, int):  # file descriptors come from subprocess pipes
            opened.append(os.fspath(file))
        return real_open(file, *rest, **kwargs)

    def record_io_open(file, *rest, **kwargs):
        if not isinstance(file, int):
            opened.append(os.fspath(file))
        return real_io_open(file, *rest, **kwargs)

    monkeypatch.setattr(preflight.subprocess, "run", record_run)
    monkeypatch.setattr(builtins, "open", record_open)
    monkeypatch.setattr(io, "open", record_io_open)
    code, _report = preflight.preflight("main", repo)
    monkeypatch.undo()

    assert code == 2
    assert commands, "the preflight must use git"
    for command in commands:
        assert command[:2] == ["git", "--no-pager"]
        sub = command[4]
        assert sub in {"symbolic-ref", "rev-parse", "merge-base", "diff", "ls-files"}
        if sub == "diff":
            assert {"--name-status", "--numstat"} & set(command), command
            assert "--no-ext-diff" in command
    repo_text = os.path.normcase(str(repo))
    assert not [p for p in opened if os.path.normcase(p).startswith(repo_text)], opened


def test_git_helper_refuses_content_commands(repo: Path) -> None:
    for command in (("show", "HEAD"), ("cat-file", "-p", "HEAD"), ("log", "-p")):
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
    content_markers = ["git diff --no-ext-diff <merge_base> HEAD --", "the Read tool for untracked"]
    for marker in content_markers:
        assert preflight_step < decision_step < position(marker), marker
    assert position("## 1. Metadata-only preflight") < preflight_step


def test_every_diff_in_the_skill_is_metadata_or_path_limited() -> None:
    diffs = [span for span in CODE_SPANS if span.startswith("git diff")]
    assert diffs
    for span in diffs:
        limited = span.rstrip().endswith("-- <paths>")
        assert limited or "--name-status" in span or "--numstat" in span, span
    for forbidden in ("git show", "git log -p", "cat-file", "...HEAD"):
        assert forbidden not in SKILL_TEXT, forbidden


def test_skill_lists_every_protected_kind() -> None:
    for name in (".config/gh", ".ssh", ".aws", "secrets/", ".env", "*.pem", "*.key", ".git/"):
        assert name in SKILL_TEXT, name


def test_skill_stops_without_fallback_and_redacts() -> None:
    for phrase in (
        "Do not fall back",
        "Do not read them",
        "Never put secret values into the draft or the chat",
        "Never read binary or large paths",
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
