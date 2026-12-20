"""PreToolUse hook: block dangerous shell commands that permission rules can miss.

Matcher: Bash|PowerShell. Fails closed (exit 2) on any error, including a command
that cannot be parsed. The analysis is text-based and best effort: it splits
compound commands, looks inside `$(...)`, backticks, subshells, `sh -c`,
`powershell -Command`, `cmd /c`, `eval` and `Invoke-Expression`, strips wrappers
such as `env` or `timeout`, and reduces full program paths to their names.
It cannot see what scripts, interpreters (`python -c`) or variables do at run time.
"""

from __future__ import annotations

import itertools
import re
import shlex
import sys
from pathlib import Path

# The hooks run with `python -I` (isolated mode), which leaves the script's own
# directory off sys.path; add it explicitly. A failed import blocks (exit 2).
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from _hooklib import require_string, run_guard, secret_reason
except ImportError as exc:  # pragma: no cover - exercised via subprocess tests
    print(
        f"Blocked by the guard_shell hook: cannot load helpers ({exc}); failing closed",
        file=sys.stderr,
    )
    sys.exit(2)

MAX_DEPTH = 6
SEPARATOR_CHARS = set(";&|(){}\n")
SUBSTITUTION = re.compile(r"\$\(((?:[^()]|\([^()]*\))*)\)")
BACKTICKS = re.compile(r"`([^`]*)`")
HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
PATH_START = re.compile(r"^(?:[A-Za-z]:[\\/]|[\\/]|~|\.{1,2}[\\/])")
POWERSHELL_DOTNET = re.compile(
    r"\[(?:System\.)?IO\.(?:File|Directory)\]::Delete|Net\.WebClient|Net\.Http\.HttpClient",
    re.IGNORECASE,
)

WRAPPERS = {"env", "nohup", "time", "command", "builtin", "exec", "nice", "stdbuf", "xargs"}
WRAPPERS_WITH_ARGUMENT = {"timeout"}
KEYWORDS = {"if", "then", "else", "elif", "fi", "do", "done", "while", "until", "!", "&"}
UNIX_SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
POWERSHELLS = {"powershell", "pwsh"}
PRIVILEGE = {"sudo", "doas", "runas"}
NETWORK = {
    "curl",
    "wget",
    "invoke-webrequest",
    "iwr",
    "invoke-restmethod",
    "irm",
    "start-bitstransfer",
}
POWERSHELL_DELETE = {"remove-item", "ri", "rm", "del", "erase", "rd", "rmdir"}
EVALUATORS = {"eval", "invoke-expression", "iex"}
# Commands whose arguments are file paths: a quoted argument with spaces is checked
# as a path even without a leading `/`, `./` or drive (for example "My Docs/.env").
PATH_COMMANDS = {
    # POSIX viewers, copiers and editors
    "cat", "tac", "less", "more", "head", "tail", "nl", "od", "xxd", "hexdump",
    "strings", "base64", "file", "stat", "wc", "sort", "uniq", "cut", "diff", "cmp",
    "cp", "mv", "ln", "install", "rsync", "scp", "tar", "zip", "unzip", "gzip",
    "touch", "chmod", "chown", "tee", "source", ".", "nano", "vi", "vim", "view",
    "emacs", "code", "open", "xdg-open", "ls", "dir",
    # PowerShell and cmd
    "get-content", "gc", "type", "set-content", "sc", "add-content", "ac",
    "out-file", "copy-item", "cpi", "copy", "move-item", "mi", "move",
    "get-item", "gi", "get-childitem", "gci", "import-csv", "notepad", "start",
    "invoke-item", "ii",
}  # fmt: skip
GIT_OPTIONS_WITH_VALUE = {
    "-C",
    "-c",
    "--git-dir",
    "--work-tree",
    "--namespace",
    "--exec-path",
    "--config-env",
}
GIT_PUSH_FORCE = {
    "--force",
    "--force-with-lease",
    "--force-if-includes",
    "--mirror",
    "--delete",
    "--prune",
}


class Blocked(Exception):
    """Raised with the reason a command is blocked."""


def program_name(word: str) -> str:
    name = re.split(r"[\\/]", word)[-1].casefold()
    for suffix in (".exe", ".cmd", ".bat", ".com", ".ps1"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return name


def scan_line(line: str, quote: str) -> tuple[str, list[int]]:
    """Track bash quoting across a line.

    Returns the quote still open at the end of the line and the positions of
    here-document operators (`<<`, not `<<<`) that are outside quotes and comments.
    """
    operators: list[int] = []
    index = 0
    while index < len(line):
        char = line[index]
        if quote:
            if char == "\\" and quote == '"':
                index += 1
            elif char == quote:
                quote = ""
        elif char == "\\":
            index += 1
        elif char in "'\"":
            quote = char
        elif char == "#" and (index == 0 or line[index - 1] in " \t;&|("):
            break
        elif line.startswith("<<", index) and not line.startswith("<<<", index):
            if index == 0 or line[index - 1] != "<":
                operators.append(index)
            index += 1
        index += 1
    return quote, operators


def strip_heredocs(command: str, depth: int) -> str:
    """Remove here-document bodies; inspect them where they would be executed."""
    lines = command.split("\n")
    kept: list[str] = []
    quote = ""
    index = 0
    while index < len(lines):
        line = lines[index]
        kept.append(line)
        index += 1
        quote, operators = scan_line(line, quote)
        for position in operators:
            match = HEREDOC.match(line, position)
            if not match:
                continue
            quoted, delimiter = match.group(1), match.group(2)
            body: list[str] = []
            while index < len(lines) and lines[index].strip() != delimiter:
                body.append(lines[index])
                index += 1
            index += 1  # skip the delimiter line
            text = "\n".join(body)
            prefix = line[:position].split()
            before = program_name(prefix[-1]) if prefix else ""
            if before in UNIX_SHELLS | POWERSHELLS:
                analyze(text, "bash" if before in UNIX_SHELLS else "powershell", depth + 1)
            elif not quoted:
                for inner in SUBSTITUTION.findall(text) + BACKTICKS.findall(text):
                    analyze(inner, "bash", depth + 1)
    return "\n".join(kept)


def strip_comments(command: str, dialect: str) -> str:
    """Remove `#` comments outside quotes, keeping line breaks (they separate commands)."""
    out: list[str] = []
    quote = ""
    index = 0
    while index < len(command):
        char = command[index]
        if quote:
            out.append(char)
            if char == "\\" and quote == '"' and dialect == "bash" and index + 1 < len(command):
                out.append(command[index + 1])
                index += 1
            elif char == quote:
                quote = ""
        elif char == "\\" and dialect == "bash" and index + 1 < len(command):
            out.extend(command[index : index + 2])
            index += 1
        elif char in "'\"":
            quote = char
            out.append(char)
        elif char == "#" and (index == 0 or command[index - 1] in " \t\n;&|("):
            while index < len(command) and command[index] != "\n":
                index += 1
            continue
        else:
            out.append(char)
        index += 1
    return "".join(out)


def tokenize(command: str, dialect: str) -> list[str]:
    lexer = shlex.shlex(
        strip_comments(command, dialect), posix=True, punctuation_chars=";&|<>(){}\n"
    )
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    if dialect == "powershell":
        lexer.escape = ""
    try:
        tokens = list(lexer)
    except ValueError as exc:
        raise Blocked(f"command could not be parsed ({exc}); failing closed") from None
    if dialect == "powershell":
        tokens = [token.replace("`", "") for token in tokens]
    return tokens


def segments(tokens: list[str]) -> list[list[str]]:
    result: list[list[str]] = [[]]
    for token in tokens:
        if token and set(token) <= SEPARATOR_CHARS:
            result.append([])
        elif token and set(token) <= set("<>"):
            continue  # redirection operator; its target stays as a word
        else:
            result[-1].append(token)
    return [segment for segment in result if segment]


def skip_wrappers(words: list[str]) -> list[str]:
    index = 0
    while index < len(words):
        word = words[index]
        name = program_name(word)
        if ASSIGNMENT.match(word) or word in KEYWORDS:
            index += 1
        elif name in WRAPPERS:
            index += 1
            while index < len(words) and words[index].startswith("-"):
                index += 1
        elif name in WRAPPERS_WITH_ARGUMENT:
            index += 1
            while index < len(words) and words[index].startswith("-"):
                index += 1
            index += 1  # duration
        else:
            break
    return words[index:]


def protected_word_reason(word: str, path_argument: bool = False) -> str | None:
    """Return why a shell word names a protected file, or None.

    A word without whitespace is checked as a path. A word with whitespace (a quoted
    argument) is checked if the command takes file paths (`path_argument`) or if it
    starts like a path (`/`, `~`, `./`, `../`,
    `C:\\`, `\\\\`), so `"/home/me/My Docs/.env"` is caught while quoted prose such as
    a commit message (`"fix: ignore .env files"`) is left alone.
    """
    candidate = word.split("=", 1)[-1] if word.startswith("-") else word
    if not candidate.strip() or "\n" in candidate:
        return None
    has_space = any(char.isspace() for char in candidate)
    if has_space and not path_argument and not PATH_START.match(candidate):
        return None
    return secret_reason(candidate)


def check_git(args: list[str]) -> None:
    index = 0
    while index < len(args) and args[index].startswith("-"):
        index += 2 if args[index] in GIT_OPTIONS_WITH_VALUE else 1
    if index >= len(args):
        return
    sub, rest = args[index], args[index + 1 :]
    if sub == "push":
        for arg in rest:
            if arg in GIT_PUSH_FORCE or arg.startswith(("--force", "--mirror", "--delete")):
                raise Blocked(f"git push with {arg} (force, mirror or delete)")
            if re.fullmatch(r"-[A-Za-z]+", arg) and set(arg[1:]) & {"f", "d"}:
                raise Blocked(f"git push with {arg} (force or delete)")
            if arg.startswith("+") or (arg.startswith(":") and len(arg) > 1):
                raise Blocked(f"git push with refspec {arg} (forced update or deletion)")
    elif sub == "reset" and "--hard" in rest:
        raise Blocked("git reset --hard")
    elif sub == "clean":
        raise Blocked("git clean")
    elif sub in ("filter-branch", "filter-repo"):
        raise Blocked(f"git {sub} (history rewrite)")
    elif sub == "branch":
        short = "".join(a[1:] for a in rest if re.fullmatch(r"-[A-Za-z]+", a))
        delete = "d" in short or "--delete" in rest
        force = "f" in short or "--force" in rest
        if "D" in short or (delete and force):
            raise Blocked("forced git branch deletion")
    elif sub == "config":
        raise Blocked("git config (changes or reveals Git configuration)")


def check_gh(args: list[str]) -> None:
    positional = [arg for arg in args if not arg.startswith("-")]
    for first, second in itertools.pairwise(positional):
        if first == "pr" and second == "merge":
            raise Blocked("gh pr merge (merging is human-only)")


def check_rm(args: list[str]) -> None:
    short = "".join(a[1:] for a in args if re.fullmatch(r"-[A-Za-z]+", a))
    recursive = bool({"r", "R"} & set(short)) or "--recursive" in args
    force = "f" in short or "--force" in args
    if recursive and force:
        raise Blocked("recursive forced deletion (rm -rf and equivalents)")


def unix_shell_script(args: list[str]) -> str | None:
    """Return the script of `sh -c SCRIPT` (also clustered, e.g. `bash -lc`)."""
    for index, arg in enumerate(args):
        if re.fullmatch(r"-[A-Za-z]*c[A-Za-z]*", arg) and index + 1 < len(args):
            return args[index + 1]
    return None


def trailing_script(args: list[str], is_flag) -> str | None:
    """Return everything after the first argument accepted by `is_flag`."""
    for index, arg in enumerate(args):
        if is_flag(arg.casefold()) and index + 1 < len(args):
            return " ".join(args[index + 1 :])
    return None


def is_powershell_command_flag(arg: str) -> bool:
    return arg == "-c" or (len(arg) >= 4 and "-command".startswith(arg))


def is_powershell_encoded_flag(arg: str) -> bool:
    return arg in ("-e", "-ec") or (len(arg) >= 3 and "-encodedcommand".startswith(arg))


def check_segment(words: list[str], dialect: str, depth: int) -> None:
    words = skip_wrappers(words)
    if not words:
        return
    name, args = program_name(words[0]), words[1:]

    path_arguments = name in PATH_COMMANDS
    for word in args:
        reason = protected_word_reason(word, path_arguments)
        if reason:
            raise Blocked(f"command references a protected file: {reason}")

    if name in PRIVILEGE:
        raise Blocked(f"privilege escalation ({name})")
    if name in NETWORK:
        raise Blocked(f"network download or request ({name})")
    if name == "git":
        check_git(args)
    elif name == "gh":
        check_gh(args)
    elif name == "rm" and dialect == "bash":
        check_rm(args)
    elif name in POWERSHELL_DELETE and (dialect == "powershell" or name == "remove-item"):
        raise Blocked(f"file deletion ({words[0]})")
    elif name == "find":
        if "-delete" in args:
            raise Blocked("find -delete")
        for flag in ("-exec", "-execdir", "-ok", "-okdir"):
            if flag in args:
                start = args.index(flag) + 1
                inner = [a for a in args[start:] if a not in (";", "+", "\\;")]
                check_segment(inner, dialect, depth + 1)
    elif name in UNIX_SHELLS:
        script = unix_shell_script(args)
        if script is not None:
            analyze(script, "bash", depth + 1)
    elif name in POWERSHELLS:
        if any(is_powershell_encoded_flag(a.casefold()) for a in args):
            raise Blocked("encoded PowerShell command cannot be inspected")
        script = trailing_script(args, is_powershell_command_flag)
        if script is not None:
            analyze(script, "powershell", depth + 1)
    elif name == "cmd":
        script = trailing_script(args, lambda a: a in ("/c", "/k"))
        if script is not None:
            analyze(script, "powershell", depth + 1)
    elif name in EVALUATORS:
        analyze(" ".join(args), dialect, depth + 1)


def analyze(command: str, dialect: str, depth: int = 0) -> None:
    if depth > MAX_DEPTH:
        raise Blocked("command nesting too deep to inspect; failing closed")
    if dialect == "powershell" and POWERSHELL_DOTNET.search(command):
        raise Blocked(".NET file deletion or web client call")
    if dialect == "bash":
        command = strip_heredocs(command, depth)
    for inner in SUBSTITUTION.findall(command):
        analyze(inner, dialect, depth + 1)
    if dialect == "bash":
        for inner in BACKTICKS.findall(command):
            analyze(inner, dialect, depth + 1)
    for segment in segments(tokenize(command, dialect)):
        check_segment(segment, dialect, depth)


def check(event: dict) -> str | None:
    tool = event["tool_name"]
    if tool not in ("Bash", "PowerShell"):
        return None  # outside this hook's matcher; nothing to judge
    command = require_string(event["tool_input"], "command")
    try:
        analyze(command, "bash" if tool == "Bash" else "powershell")
    except Blocked as blocked:
        return str(blocked)
    return None


def main() -> int:
    return run_guard("guard_shell", check)


if __name__ == "__main__":
    sys.exit(main())
