"""Tests for `.claude/hooks/guard_shell.py`. Commands are text only; none is executed."""

from __future__ import annotations

import shlex
import sys
import time
from pathlib import Path

import guard_shell
import pytest
from conftest import MALFORMED_INPUTS, event, is_event_for_other_tool, run_hook

BLOCKED_BASH = [
    "git push --force",
    "git push origin main --force",
    "git push -f origin main",
    "git push -uf origin main",
    "git push --force-with-lease",
    "git push --force-with-lease=main:abc origin main",
    "git push --mirror",
    "git push origin --delete feature",
    "git push origin :feature",
    "git push origin +main",
    "git -C . push -f",
    "git -c core.pager=cat push --force",
    "/usr/bin/git push --force",
    '"/c/Program Files/Git/bin/git.exe" push --force',
    "git reset --hard HEAD~1",
    "git clean -fdx",
    "git filter-branch --tree-filter x",
    "git branch -D feature",
    "git branch --delete --force feature",
    "git branch -df feature",
    "git config user.email x@example.com",
    "gh pr merge 5",
    "gh -R owner/repo pr merge 5 --squash",
    "gh pr merge --help",
    "rm -rf build",
    "rm -fr build",
    "rm -r -f build",
    "rm --recursive --force build",
    "rm -Rf build",
    "sudo ls",
    "curl https://example.com",
    "/usr/bin/curl -s https://example.com",
    "wget https://example.com",
    "echo ok && git push --force",
    "echo ok; rm -rf build",
    "false || git reset --hard",
    "ls | xargs rm -rf",
    "(git push --force)",
    "echo $(git push --force)",
    'echo "$(rm -rf build)"',
    "echo `curl https://example.com`",
    "sh -c 'git push --force'",
    'bash -lc "rm -rf build"',
    "env GIT_TRACE=1 git push --force",
    "FOO=1 git push --force",
    "timeout 5 git push --force",
    "nohup rm -rf build",
    'eval "git push --force"',
    "find . -name '*.pyc' -delete",
    "find . -exec rm -rf {} ;",
    "cat .env",
    "cat < .env",
    "source .env.local",
    "type secrets/token.txt",
    "ls ~/.ssh",
    "cat ~/.aws/credentials",
    "cp server.pem /tmp",
    "docker run --env-file=.env image",
    "ls # comment\nrm -rf build",
    "echo issue#3\nrm -rf build",
    'echo "<<A"\nrm -rf build\nA',
    "echo hi # <<A\nrm -rf build\nA",
    'cat <<<"A"\nrm -rf build',
    "bash <<'EOF'\ngit push --force\nEOF",
    "cat <<EOF\n$(rm -rf build)\nEOF",
    "powershell -Command Remove-Item build -Recurse",
    "pwsh -c 'Invoke-WebRequest https://example.com'",
    "powershell -EncodedCommand ZQBjAGgAbwA=",
    "cmd /c del build",
    "Remove-Item build",
    "echo 'unterminated",
    # PR #6 review: protected paths inside quoted arguments with spaces
    'cat "/home/me/My Docs/.env"',
    "cat '/c/Users/me/Some Dir/secrets/token.txt'",
    'cp "./My Keys/server.pem" backup.pem',
    'less "~/Cloud Drive/.aws/credentials"',
    'cat "../Shared Folder/.env.production"',
    # Second review: quoted relative paths with spaces, no ./ or ../ prefix
    'cat "My Docs/.env"',
    "less 'project files/.env.local'",
    'cp "Shared Keys/server.pem" /tmp/out',
    'head -n 3 "backup dir/secrets/token.txt"',
    'tail --lines=5 "old config/.aws/credentials"',
    'source "my env/.env"',
    'tar czf out.tgz "home copy/.ssh"',
    'cat "My Docs/notes.txt" "My Docs/.env"',
]

ALLOWED_BASH = [
    "git status --short",
    "git diff",
    "git log --oneline -5 --grep=force",
    "git push",
    "git push origin feat/hooks",
    "git push -u origin feat/hooks",
    "git commit -m 'fix rm -rf docs'",
    'git commit -m "mention git push --force in docs"',
    "git branch -d merged-branch",
    "git reset --soft HEAD~1",
    "uv run --locked pytest",
    "uv run --locked ruff check",
    "echo curl",
    'echo ".env is ignored"',
    'grep -rn "git push --force" docs',
    "ls docs/security-model.md",
    "rm build.log",
    "rmdir empty-dir",
    "python -m pytest -k rm",
    "cat README.md",
    "cat <<'EOF'\ngit push --force\nrm -rf /\nEOF",
    "python - <<'EOF'\nprint('git push --force')\nEOF",
    "ls # git push --force",
    "echo '<<A' && echo done",
    "gh pr view 5",
    "gh pr create --title x --body y",
    "cat docs/environment.md",
    "ls .envrc",
    "cat keys.py",
    # PR #6 review: ordinary quoted text and commit messages stay allowed
    'git commit -m "fix: ignore .env files"',
    'git commit -m "rotate keys described in docs/server.pem guide"',
    'git commit -m "docs: mention ~/.ssh setup in the guide"',
    "echo 'see ./docs for secrets handling'",
    'cat "/home/me/My Docs/notes.txt"',
    'cat "My Docs/notes.txt"',
    'cp "Shared Docs/report.pdf" out.pdf',
    'git commit -m "move My Docs/.env handling to config"',
    'git commit --message="ignore Shared Keys/server.pem in docs"',
    'echo "copy My Docs/.env manually"',
    'printf "%s\\n" "see secrets dir/README"',
    'gh pr create --title "Handle My Docs/.env paths" --body "Fixes quoted paths"',
    'git commit -m "stop tracking config/.env"',
    'git commit -m "remove docs/secrets/notes"',
    'git commit -m "rename the cert to server.pem"',
]

BLOCKED_POWERSHELL = [
    "Remove-Item build -Recurse -Force",
    "Remove-Item file.txt",
    "rm build",
    "del file.txt",
    "ri file.txt",
    "rd build",
    "R`emove-Item file.txt",
    "Get-ChildItem | ForEach-Object { Remove-Item $_ }",
    "[System.IO.File]::Delete('x')",
    "Invoke-WebRequest https://example.com",
    "iwr https://example.com",
    "irm https://example.com",
    "curl https://example.com",
    "(New-Object Net.WebClient).DownloadString('https://example.com')",
    "git push --force",
    "& git push -f",
    "& 'C:\\Program Files\\Git\\cmd\\git.exe' push --force",
    "gh pr merge 5",
    "Invoke-Expression 'git push --force'",
    "iex 'Remove-Item x'",
    "Get-Content .env",
    "Get-Content C:\\Users\\me\\.ssh\\id_ed25519",
    "git status; git reset --hard",
    "Get-Content 'C:\\Users\\Me\\My Files\\.ssh\\id_ed25519'",
    'Get-Content "C:/Users/Me/Some Dir/.env"',
    'Copy-Item "D:\\Old Backups\\secrets\\a.txt" .',
    'Get-Content "My Files\\.ssh\\id_ed25519"',
    "type 'Old Backups\\.env'",
    'Copy-Item -Path "Shared Keys\\server.key" -Destination out.txt',
]

ALLOWED_POWERSHELL = [
    "git status --short",
    "Get-ChildItem C:\\Development",
    "uv run --locked pytest",
    "Write-Output 'Remove-Item is denied'",
    "Get-Content README.md",
    "git log --oneline -5",
    'git commit -m "Remove secrets/ mention from docs"',
    'Get-Content "C:\\Users\\Me\\My Files\\notes.txt"',
    'Get-Content "My Files\\notes.txt"',
    'Write-Output "copy My Files\\.env by hand"',
]


def decide(tool: str, command: str) -> str | None:
    return guard_shell.check(event(tool, {"command": command}))


@pytest.mark.parametrize("command", BLOCKED_BASH)
def test_blocks_dangerous_bash(command: str) -> None:
    assert decide("Bash", command), f"not blocked: {command!r}"


@pytest.mark.parametrize("command", ALLOWED_BASH)
def test_allows_harmless_bash(command: str) -> None:
    assert decide("Bash", command) is None


@pytest.mark.parametrize("command", BLOCKED_POWERSHELL)
def test_blocks_dangerous_powershell(command: str) -> None:
    assert decide("PowerShell", command), f"not blocked: {command!r}"


@pytest.mark.parametrize("command", ALLOWED_POWERSHELL)
def test_allows_harmless_powershell(command: str) -> None:
    assert decide("PowerShell", command) is None


def test_reason_names_the_rule() -> None:
    assert "git push with --force" in decide("Bash", "git push origin main --force")
    assert "merging is human-only" in decide("Bash", "gh pr merge 1")


def test_other_tools_are_not_judged() -> None:
    assert guard_shell.check(event("Read", {"file_path": "x"})) is None


def test_deep_nesting_fails_closed() -> None:
    command = "echo ok"
    for _ in range(guard_shell.MAX_DEPTH + 2):
        command = f"sh -c {shlex.quote(command)}"
    assert "too deep" in decide("Bash", command)


def test_blocked_command_exit_code_and_message() -> None:
    run = run_hook("guard_shell.py", event("Bash", {"command": "git push --force"}))
    assert run.returncode == 2
    assert "Blocked by the guard_shell hook" in run.stderr
    assert run.stdout == ""  # never an "allow" decision


def test_allowed_command_exit_code() -> None:
    run = run_hook("guard_shell.py", event("PowerShell", {"command": "git status"}))
    assert (run.returncode, run.stdout, run.stderr) == (0, "", "")


@pytest.mark.parametrize("payload", MALFORMED_INPUTS, ids=range(len(MALFORMED_INPUTS)))
def test_malformed_input_fails_closed(payload: bytes) -> None:
    run = run_hook("guard_shell.py", payload)
    assert run.stdout == ""
    if is_event_for_other_tool(payload, {"Bash", "PowerShell"}):
        assert run.returncode == 0  # e.g. a Read event: not this hook's business
    else:
        assert run.returncode == 2
        assert "failing closed" in run.stderr


def test_internal_error_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(*_args: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(guard_shell, "analyze", broken)
    monkeypatch.setattr(
        "sys.stdin", type("S", (), {"buffer": _Bytes(b'{"tool_name":"Bash","tool_input":{}}')})
    )
    assert guard_shell.main() == 2


class _Bytes:
    def __init__(self, data: bytes) -> None:
        self.data = data

    def read(self, _size: int = -1) -> bytes:
        return self.data


def test_missing_helper_module_fails_closed(tmp_path) -> None:
    isolated = tmp_path / "guard_shell.py"
    isolated.write_text(Path(guard_shell.__file__).read_text(encoding="utf-8"), encoding="utf-8")
    run = run_hook("", event("Bash", {"command": "ls"}), argv=[sys.executable, "-I", str(isolated)])
    assert run.returncode == 2
    assert "cannot load helpers" in run.stderr


def test_subprocess_runs_under_two_seconds() -> None:
    run = run_hook("guard_shell.py", event("Bash", {"command": "git status && git diff"}))
    assert run.returncode == 0
    assert run.seconds < 2.0


def test_analysis_is_fast_for_long_commands() -> None:
    command = " && ".join(f"git status --short path{i}" for i in range(500))
    start = time.perf_counter()
    assert decide("Bash", command) is None
    assert time.perf_counter() - start < 0.5
