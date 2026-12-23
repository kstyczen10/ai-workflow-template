"""Tests of the finished container image (Spec 003, AC-1 and AC-3 to AC-8).

They need Docker and run only with RELEASENOTE_IMAGE (the CI job "Docker image (build and
test)"). Checks that return a list of problems are also run on temporary negative-control
images, to show that they can fail.
"""

from __future__ import annotations

import datetime
import functools
import json
import os
import shutil
import time
from pathlib import Path

import pytest

from container.docker_helpers import (
    IMAGE,
    ISOLATION,
    MEMORY_LIMIT,
    PLATFORM,
    PYTHON,
    ROOT,
    USER_ID,
    base_image,
    built,
    container,
    docker,
    filesystem,
    golden_input,
    host,
    inspect,
    mount,
    run,
    run_python,
)
from releasenote import __version__
from releasenote.messages import MAX_INPUT_BYTES, MAX_MESSAGES

if not IMAGE:
    pytest.skip(
        "container tests need RELEASENOTE_IMAGE (see docs/docker.md)", allow_module_level=True
    )

BASE = ("--current", "1.2.3", "--date", "2026-12-22")
FEATURE = b"feat: x"
SITE = "/usr/local/lib/python3.13/site-packages"
MODULES = {path.name for path in (ROOT / "src/releasenote").glob("*.py")}
METADATA = {
    "INSTALLER",
    "METADATA",
    "RECORD",
    "REQUESTED",
    "WHEEL",
    "direct_url.json",
    "licenses",
    "licenses/LICENSE",
    "uv_cache.json",
}
ALLOWED = [
    "pyproject.toml",
    "README.md",
    "LICENSE",
    "docker/build-constraints.txt",
    *sorted(f"src/releasenote/{name}" for name in MODULES),
]
MARKER = "SYNTHETIC-CONTEXT-MARKER-7f3a"
UNEXPECTED = [
    ".env",
    "id_rsa",
    "tests/x.py",
    "src/releasenote/.env",
    "src/releasenote/extra.py",
    "src/releasenote/notes.txt",
    "src/releasenote/sub/hidden.py",
]
ADDED_TOOLS = ["uv", "ruff", "pytest", "pre-commit", "hatchling"]
MIB = 2**20


def readable(folder: Path, name: str, data: bytes) -> Path:
    """A file that the user of the image can read; pytest's folders are private."""
    folder.chmod(0o755)
    path = folder / name
    path.write_bytes(data)
    path.chmod(0o644)
    return path


# --- checks that must fail for the negative-control images --------------------------------


def user_problems(image: str) -> list[str]:
    """AC-3: fixed numeric user, in the configuration and in the running process."""
    problems = []
    if (configured := inspect(image)["Config"].get("User", "")) != f"{USER_ID}:{USER_ID}":
        problems.append(f"configured user {configured!r}")
    actual = run_python("import os; print(*os.getresuid(), *os.getresgid())", image=image).split()
    if set(actual) != {str(USER_ID)}:
        problems.append(f"running as {actual}")
    return problems


def import_problems(image: str, folder: Path) -> list[str]:
    """AC-3: modules in the working directory and in PYTHONPATH are not imported."""
    folder.mkdir()
    for name in ("json.py", "argparse.py", "releasenote.py"):
        readable(folder, name, b"print('SHADOW')\nraise SystemExit(99)\n")
    options = [*mount(folder, "/work"), "--env", "PYTHONPATH=/work"]
    result = run(*BASE, data=FEATURE, image=image, options=options)
    return [] if result == host(*BASE, data=FEATURE) else [f"result {result}"]


@functools.cache
def base_filesystem() -> dict[str, tuple]:
    return filesystem(base_image())


def content_problems(image: str) -> list[str]:
    """AC-4: exactly the installed package and /work are added; no base file is different."""
    base, actual = base_filesystem(), filesystem(image)
    info = f"{SITE}/releasenote-{__version__}.dist-info"
    expected = {"/work", f"{SITE}/releasenote", info}
    expected |= {f"{SITE}/releasenote/{name}" for name in MODULES}
    expected |= {f"{info}/{name}" for name in METADATA}
    added = actual.keys() - base.keys()
    return [
        *(f"unexpected {path}" for path in sorted(added - expected)),
        *(f"missing {path}" for path in sorted(expected - added)),
        *(f"removed {path}" for path in sorted(base.keys() - actual.keys())),
        *(f"changed {path}" for path in sorted(base) if actual.get(path, base[path]) != base[path]),
    ]


def tool_problems(image: str) -> list[str]:
    """AC-4: tools added for building or development can be neither found nor imported."""
    code = (
        "import importlib.util, shutil, sys\n"
        "for name in sys.argv[1:]:\n"
        "    if shutil.which(name): print('program', name)\n"
        "    if importlib.util.find_spec(name.replace('-', '_')): print('module', name)\n"
    )
    return run_python(code, *ADDED_TOOLS, image=image).splitlines()


# --- platform, user and isolation (AC-1, AC-3) --------------------------------------------


def test_platform(record_property) -> None:
    """H2: the tested image is the linux/amd64 image."""
    config = inspect(IMAGE)
    assert (config["Os"], config["Architecture"]) == ("linux", "amd64")
    code = (
        "import platform; print(platform.system(), platform.machine(), platform.python_version())"
    )
    actual = run_python(code).split()
    record_property("platform in the container", " ".join(actual))
    assert actual[:2] == ["Linux", "x86_64"]


def test_user() -> None:
    """AC-3."""
    assert user_problems(IMAGE) == []


def test_modules_in_the_working_directory_are_not_imported(tmp_path: Path) -> None:
    """AC-3."""
    assert import_problems(IMAGE, tmp_path / "shadow") == []


def test_restrictions_are_active() -> None:
    """AC-3: the behaviour tests really run without network, capabilities and writes."""
    code = (
        "import errno, json, os, socket\n"
        "status = dict(line.split(':', 1) for line in open('/proc/self/status'))\n"
        "errors = []\n"
        "for path in ('/x', '/work/x', '/tmp/x'):\n"
        "    try: open(path, 'w')\n"
        "    except OSError as exc: errors.append(errno.errorcode[exc.errno])\n"
        "print(json.dumps({'errors': errors, 'caps': status['CapEff'].strip(),\n"
        "    'bounding': status['CapBnd'].strip(), 'nnp': status['NoNewPrivs'].strip(),\n"
        "    'interfaces': [name for _, name in socket.if_nameindex()]}))\n"
    )
    actual = json.loads(run_python(code))
    assert actual["errors"] == ["EROFS"] * 3
    assert int(actual["caps"], 16) == int(actual["bounding"], 16) == 0
    assert actual["nnp"] == "1"
    assert actual["interfaces"] == ["lo"]


# --- behaviour (AC-5) ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("args", "data", "code"),
    [
        (["--help"], b"", 0),
        ([], b"", 2),
        ([*BASE], FEATURE, 0),
        ([*BASE], b"docs: x", 3),
        ([*BASE], b"feat: x\0not a commit", 0),
        ([*BASE], b"docs: x\0not a commit", 3),
        ([*BASE, "--strict"], b"feat: x\0not a commit", 4),
        ([*BASE], "feat: ünïcode ✓ 日本\0fix: y".encode(), 0),
        ([*BASE], b"\xef\xbb\xbffeat: x", 0),
        ([*BASE], b"feat: x\r\n\r\nBREAKING CHANGE: a\r\nb\r\n", 0),
        ([*BASE, "--input-format", "lines"], b"feat: x\r\nfix: y\r\n", 0),
        ([*BASE], b"feat: \xff", 2),
        ([*BASE, "/work/none"], b"", 2),
        ([*BASE, "/work"], b"", 2),
    ],
)
def test_same_result_as_outside(args: list[str], data: bytes, code: int) -> None:
    """AC-5: exit code, stdout and stderr are the same bytes as outside the container."""
    actual = run(*args, data=data)
    if args[-1:] == ["/work"]:  # exists only in the container
        assert actual[:2] == (2, b"") and b"cannot read /work: Is a directory" in actual[2]
    else:
        assert actual == host(*args, data=data)
    assert actual[0] == code
    assert b"Traceback" not in actual[2]


def test_stdin_dash_and_mounted_file(tmp_path: Path) -> None:
    """AC-5: three ways to give NUL-separated input."""
    data = golden_input()
    assert b"\0" in data
    options = mount(readable(tmp_path, "commits.bin", data), "/work/commits.bin")
    expected = host(*BASE, data=data)
    assert expected[0] == 0
    assert run(*BASE, data=data) == expected
    assert run(*BASE, "-", data=data) == expected
    assert run(*BASE, "commits.bin", options=options) == expected


def test_without_i_the_input_is_empty() -> None:
    """AC-5: a forgotten `-i` looks like "no release"."""
    code, out, _err = run(*BASE, data=FEATURE, interactive=False)
    assert (code, out) == (3, b"")


def test_file_of_another_user(tmp_path: Path) -> None:
    """AC-5: an owner-only file is unreadable, except with `--user`."""
    path = readable(tmp_path, "commits.bin", FEATURE)
    path.chmod(0o600)
    options = mount(path, "/work/commits.bin")
    code, out, err = run(*BASE, "commits.bin", options=options)
    assert (code, out) == (2, b"") and err.count(b"\n") == 1
    assert b"cannot read commits.bin: Permission denied" in err
    options += ["--user", f"{os.getuid()}:{os.getgid()}"]
    assert run(*BASE, "commits.bin", options=options) == host(*BASE, data=FEATURE)


def test_exit_codes_of_docker_itself() -> None:
    """Edge case: these codes do not come from `releasenote`."""
    missing = ["--mount", "type=bind,src=/does-not-exist,dst=/work/x,readonly"]
    assert run(*BASE, options=missing)[0] == 125
    assert run(options=["--entrypoint", "/etc/passwd"])[0] == 126
    assert run(options=["--entrypoint", "/does-not-exist"])[0] == 127


# --- identical bytes (AC-6) ---------------------------------------------------------------


def test_golden_output() -> None:
    """AC-6: two runs, a run outside, and another time zone and locale."""
    data = golden_input()
    golden = (ROOT / "tests/fixtures/changelog/expected-section.md").read_bytes()
    # The fixture has a fixed version; the command computes it from the breaking changes.
    assert golden.startswith(b"## [1.3.0] - 2026-12-22\n")
    expected = golden.replace(b"[1.3.0]", b"[2.0.0]", 1)
    other = ["--env", "TZ=Pacific/Kiritimati", "--env", "LC_ALL=C", "--env", "PYTHONUTF8=0"]
    results = [run(*BASE, data=data), run(*BASE, data=data), run(*BASE, data=data, options=other)]
    results.append(host(*BASE, data=data))
    assert [(code, out) for code, out, _err in results] == [(0, expected)] * 4


def test_default_date_is_utc() -> None:
    """Edge case: the time zone does not change the default date."""
    before = datetime.datetime.now(datetime.UTC).date()
    options = ["--env", "TZ=Pacific/Kiritimati"]
    code, out, _err = run("--current", "1.2.3", data=FEATURE, options=options)
    after = datetime.datetime.now(datetime.UTC).date()
    assert code == 0
    assert out.splitlines()[0].decode() in {f"## [1.3.0] - {day}" for day in (before, after)}


# --- build context and contents (AC-4) ----------------------------------------------------


@pytest.fixture(scope="module")
def dirty_context(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A copy of the allowed files with synthetic unexpected files next to them."""
    folder = tmp_path_factory.mktemp("context")
    for name in [*ALLOWED, ".dockerignore"]:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, folder / name)
    for name in UNEXPECTED:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(f"{MARKER} = 1\n", encoding="utf-8")
    return folder


def context_files(context: Path, output: Path) -> set[str]:
    """Every file that Docker receives from the build context."""
    recipe = str(ROOT / "tests/container/context.Dockerfile")
    options = ["--provenance=false", "--output", f"type=local,dest={output}"]
    docker("build", "--no-cache", *PLATFORM, *options, "--file", recipe, str(context), timeout=300)
    return {p.relative_to(output).as_posix() for p in output.rglob("*") if not p.is_dir()}


def test_context_contains_only_the_allowlist(dirty_context: Path, tmp_path: Path) -> None:
    """AC-4: with the control that the unexpected files are found without `.dockerignore`."""
    assert context_files(dirty_context, tmp_path / "with") == set(ALLOWED)
    without = tmp_path / "copy"
    shutil.copytree(dirty_context, without)
    (without / ".dockerignore").unlink()
    assert context_files(without, tmp_path / "without") == {*ALLOWED, *UNEXPECTED}


def test_contents() -> None:
    """AC-4: the image under test."""
    assert content_problems(IMAGE) == []
    assert tool_problems(IMAGE) == []


def test_contents_with_unexpected_files_in_the_context(dirty_context: Path) -> None:
    """AC-4: an image built next to unexpected files has the same contents and no marker."""
    with built(dirty_context, ROOT / "Dockerfile") as image:
        assert content_problems(image) == []
        added = filesystem(image).items() - base_filesystem().items()
        modules = {f"{SITE}/releasenote/{name}" for name in MODULES}
        expected = {k: v for k, v in filesystem(IMAGE).items() if k in modules}
        assert {k: v for k, v in added if k in modules} == expected
        history = docker("history", "--no-trunc", "--format", "{{json .}}", image).stdout.decode()
        assert MARKER not in history + json.dumps(inspect(image))


def test_configuration_adds_nothing_to_the_environment() -> None:
    """AC-4: the environment is the one of the base image; no build argument in the history."""
    docker("pull", *PLATFORM, base_image(), timeout=300)
    assert inspect(IMAGE)["Config"]["Env"] == inspect(base_image())["Config"]["Env"]
    history = docker("history", "--no-trunc", "--format", "{{.CreatedBy}}", IMAGE).stdout.decode()
    assert "ARG " not in history and "uv" not in history.split()


def test_packages(record_property) -> None:
    """AC-4: base packages plus `releasenote`; the same Debian packages. Records base tools."""
    code = (
        "import importlib.metadata as m\n"
        'print(*sorted(f"{d.name}=={d.version}" for d in m.distributions()))'
    )
    ours, base = (set(run_python(code, image=i).split()) for i in (IMAGE, base_image()))
    assert ours - base == {f"releasenote=={__version__}"} and base <= ours
    options = ["--entrypoint", "/usr/bin/dpkg-query"]
    debian = [run("-W", image=i, options=options) for i in (IMAGE, base_image())]
    assert debian[0][0] == 0 and debian[0] == debian[1]
    names = [line.split("\t")[0] for line in debian[0][1].decode().splitlines()]
    assert len(names) > 50
    record_property("Python packages of the base image", " ".join(sorted(base)))
    record_property(f"Debian packages of the base image ({len(names)})", " ".join(names))
    which = "import shutil, sys; print(*(n for n in sys.argv[1:] if shutil.which(n)))"
    tools = [
        "sh",
        "bash",
        "apt",
        "dpkg",
        "perl",
        "pip",
        "idle",
        "pydoc",
        "git",
        "gcc",
        "make",
        "curl",
        "wget",
    ]
    record_property(
        "tools of the base image", run_python(which, *tools, image=base_image()).strip()
    )


# --- negative controls (H2) ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("old", "new", "check", "expected"),
    [
        ("USER 10001:10001\n", "", "user", "running as ['0', '0', '0', '0', '0', '0']"),
        ('"-I", ', "", "import", "SHADOW"),
        (
            "USER 10001:10001\n",
            "COPY --from=uv /uv /usr/local/bin/uv\nUSER 10001:10001\n",
            "content",
            "unexpected /usr/local/bin/uv",
        ),
        (
            "USER 10001:10001\n",
            "COPY --from=uv /uv /usr/local/bin/uv\nUSER 10001:10001\n",
            "tool",
            "program uv",
        ),
        (
            "USER 10001:10001\n",
            "RUN rm /etc/debian_version && chmod 700 /etc/passwd\nUSER 10001:10001\n",
            "content",
            "removed /etc/debian_version; changed /etc/passwd",
        ),
    ],
    ids=["no-user", "no-isolated-mode", "added-tool-file", "added-tool", "changed-base"],
)
def test_checks_find_a_wrong_image(
    old: str, new: str, check: str, expected: str, tmp_path: Path
) -> None:
    """The checks above can fail: each temporary image has one deliberate defect."""
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert text.count(old) == 1
    recipe = tmp_path / "negative-control.Dockerfile"
    recipe.write_text(text.replace(old, new), encoding="utf-8")
    checks = {
        "user": user_problems,
        "import": lambda image: import_problems(image, tmp_path / "shadow"),
        "content": content_problems,
        "tool": tool_problems,
    }
    with built(ROOT, recipe) as image:
        problems = "; ".join(checks[check](image))
    assert expected in problems


# --- size, memory and time (AC-7) ---------------------------------------------------------


def test_image_size(record_property) -> None:
    """H2: record the real size; the package itself is small."""
    docker("pull", *PLATFORM, base_image(), timeout=300)
    size, base = inspect(IMAGE)["Size"], inspect(base_image())["Size"]
    added = sum(
        entry[5] for path, entry in filesystem(IMAGE).items() if path not in base_filesystem()
    )
    # Docker's containerd image store ("overlayfs") reports the compressed size.
    record_property("image size (docker inspect)", f"{size} bytes ({size / 1e6:.1f} MB)")
    record_property("base image size (docker inspect)", f"{base} bytes ({base / 1e6:.1f} MB)")
    unpacked = sum(entry[5] for entry in filesystem(IMAGE).values())
    record_property("unpacked files of the image", f"{unpacked} bytes ({unpacked / 1e6:.1f} MB)")
    record_property("files added to the base image", f"{added} bytes")
    record_property(
        "image store", docker("info", "--format", "{{.Driver}}").stdout.decode().strip()
    )
    assert 0 < added < 1_000_000


def filled(prefix: bytes, unit: bytes) -> bytes:
    """As many units as fit into the size limit."""
    return prefix + unit * ((MAX_INPUT_BYTES - len(prefix)) // len(unit))


LARGE = {
    "two million short footers": lambda: filled(b"feat: x\n\n", b"a: b\n"),
    "long breaking footers": lambda: filled(b"feat: x\n\n", b"BREAKING CHANGE: a\n"),
    "one description of <": lambda: filled(b"feat: ", b"<"),
    "digits only": lambda: filled(b"feat: ", b"1"),
    "100000 messages": lambda: (
        (b"feat: ".ljust(MAX_INPUT_BYTES // MAX_MESSAGES - 1, b"a") + b"\0") * MAX_MESSAGES
    ),
}
LIMIT = ["--memory", MEMORY_LIMIT, "--memory-swap", MEMORY_LIMIT]
LIMIT_BYTES = int(MEMORY_LIMIT.removesuffix("g")) * 1024 * MIB
LOW_LIMIT = "256m"
MEASURE = """\
import json, pathlib, resource, subprocess, sys, time
start = time.perf_counter()
code = subprocess.call([sys.executable, "-I", "-m", "releasenote", *sys.argv[1:]])
seconds = time.perf_counter() - start
group = pathlib.Path("/sys/fs/cgroup")
values = {name: (group / name).read_text().strip()
          for name in ("memory.peak", "memory.max", "memory.swap.max")}
values |= {"seconds": seconds,
           "resident": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss * 1024}
print("MEASURED" + json.dumps(values), file=sys.stderr)
sys.exit(code)
"""


@pytest.mark.parametrize("name", LARGE)
def test_large_input_within_the_limit(name: str, tmp_path: Path, record_property) -> None:
    """AC-7: correct output within the documented limit, no swap, at least 20% free."""
    data = LARGE[name]()
    assert MAX_INPUT_BYTES * 0.99 < len(data) <= MAX_INPUT_BYTES
    path = readable(tmp_path, "commits.bin", data)
    options = [*LIMIT, "--entrypoint", PYTHON, *mount(path, "/work/commits.bin")]
    start = time.perf_counter()
    code, out, err = run("-I", "-c", MEASURE, *BASE, "commits.bin", options=options)
    total = time.perf_counter() - start
    assert code == 0, err
    values = json.loads(err.decode().rpartition("MEASURED")[2])
    peak = int(values["memory.peak"])
    record_property(
        name,
        f"{len(data)} bytes; memory.peak {peak / MIB:.0f} MiB; "
        f"resident {values['resident'] / MIB:.0f} MiB; "
        f"command {values['seconds']:.1f} s; with container start {total:.1f} s",
    )
    assert (int(values["memory.max"]), values["memory.swap.max"]) == (LIMIT_BYTES, "0")
    assert out and out == host(*BASE, str(path))[1]
    assert peak <= LIMIT_BYTES * 0.8, "less than 20% free: stop and ask (plan, P-5)"


def test_one_byte_too_many(tmp_path: Path) -> None:
    """AC-7."""
    path = readable(tmp_path, "commits.bin", b"feat: ".ljust(MAX_INPUT_BYTES + 1, b"a"))
    options = [*LIMIT, *mount(path, "/work/commits.bin")]
    code, out, err = run(*BASE, "commits.bin", options=options)
    assert (code, out) == (2, b"") and b"Traceback" not in err


# --- out of memory (AC-8) -----------------------------------------------------------------


def state_after(path: Path, memory: str) -> tuple[bool, int, bytes]:
    """Run the plain command to its end; give `OOMKilled`, the exit code and stdout."""
    limits = ["--memory", memory, "--memory-swap", memory]
    file = mount(path, "/work/commits.bin")
    with container(*ISOLATION, *limits, *file, IMAGE, *BASE, "commits.bin") as name:
        done = docker("start", "--attach", name, check=False)
        state = inspect(name)["State"]
        assert state["Status"] == "exited" and state["ExitCode"] == done.returncode, state
        return state["OOMKilled"], state["ExitCode"], done.stdout


def test_out_of_memory(tmp_path: Path, record_property) -> None:
    """AC-8: the kernel stops the command; two controls show that the limit is the reason."""
    large = readable(tmp_path, "large.bin", LARGE["two million short footers"]())
    small = readable(tmp_path, "small.bin", FEATURE)
    killed = state_after(large, LOW_LIMIT)
    record_property("out of memory", f"limit {LOW_LIMIT}: OOMKilled {killed[0]}, code {killed[1]}")
    assert killed == (True, 137, b"")
    assert state_after(small, LOW_LIMIT) == (False, *host(*BASE, data=FEATURE)[:2])
    oom, code, out = state_after(large, MEMORY_LIMIT)
    assert (oom, code) == (False, 0) and out
