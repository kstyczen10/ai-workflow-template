"""Static checks of the Docker files, on every platform and without Docker (Spec 003).

The image itself is tested in `tests/container/`, in CI only.
"""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from releasenote.cli import ExitCode

ROOT = Path(__file__).resolve().parents[1]
PINNED_IMAGE = re.compile(r"[a-z0-9./-]+:\d+\.\d+\.\d+[a-z0-9.-]*@sha256:[0-9a-f]{64}")
CONSTRAINT = re.compile(r"[a-z0-9-]+==[0-9][0-9.]*( --hash=sha256:[0-9a-f]{64})+")
BUILD_TOOLS = {"hatchling", "packaging", "pathspec", "pluggy", "tomlkit", "trove-classifiers"}
JOB_NAME = "Docker image (build and test)"


def read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def logical_lines(text: str) -> list[str]:
    """Lines without comments and blank lines; continued lines are joined."""
    kept = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    joined = re.sub(r"\s*\\\n\s*", " ", kept)
    return [line.strip() for line in joined.splitlines() if line.strip()]


def stages(text: str) -> list[list[str]]:
    """The instructions of every stage; each list starts with its FROM."""
    result: list[list[str]] = []
    for line in logical_lines(text):
        if line.startswith("FROM "):
            result.append([])
        result[-1].append(line)
    return result


def image_problems(text: str) -> list[str]:
    """FROM and COPY --from values that are neither pinned nor an earlier stage (AC-2)."""
    problems, names = [], set()
    for line in logical_lines(text):
        parts = line.split()
        if parts[0] == "FROM":
            if parts[1] not in names and not PINNED_IMAGE.fullmatch(parts[1]):
                problems.append(line)
            if len(parts) == 4 and parts[2] == "AS":
                names.add(parts[3])
        for source in re.findall(r"(?:--from=|,from=)([^\s,]+)", line):
            if source not in names:
                problems.append(line)
    return problems


def helper_constant(name: str) -> object:
    """A constant of the container tests, read without importing them."""
    tree = ast.parse(read("tests/container/docker_helpers.py"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == name:
            return ast.literal_eval(node.value)
    raise AssertionError(f"no constant {name}")


# --- Dockerfile (AC-1, AC-2, AC-3) --------------------------------------------------------


def test_every_image_has_a_version_and_a_digest() -> None:
    """AC-2."""
    text = read("Dockerfile")
    assert image_problems(text) == []
    assert not re.search(r"^#\s*(syntax|escape|check)\s*=", text, re.M | re.I)


@pytest.mark.parametrize(
    "line",
    [
        "FROM python:3.13.18-slim-trixie",
        "FROM python@sha256:" + "0" * 64,
        "FROM python:3.13-slim@sha256:" + "0" * 64,
        "FROM python:latest@sha256:" + "0" * 64,
        "FROM python:3.13.18@sha256:" + "0" * 63,
        "FROM other",
        "COPY --from=python:3.13 /a /b",
        "RUN --mount=type=bind,from=python:3.13,target=/x true",
    ],
)
def test_unpinned_images_are_found(line: str) -> None:
    """AC-2: the check above can fail."""
    assert image_problems(line) == [line]


def test_stages() -> None:
    """AC-1: three stages; both Python stages use the same image."""
    uv, build, runtime = stages(read("Dockerfile"))
    assert uv[0].startswith("FROM ghcr.io/astral-sh/uv:") and len(uv) == 1
    assert build[0].startswith("FROM python:3.13.") and build[0].endswith(" AS build")
    assert runtime[0] == build[0].removesuffix(" AS build")


def test_runtime_stage() -> None:
    """AC-1, AC-3: only the installed package is added; numeric user; isolated exec form."""
    runtime = stages(read("Dockerfile"))[-1]
    assert [line.split()[0] for line in runtime] == [
        "FROM",
        "COPY",
        "WORKDIR",
        "USER",
        "ENTRYPOINT",
    ]
    assert runtime[1] == "COPY --from=build /opt/site/ /usr/local/lib/python3.13/site-packages/"
    user = re.fullmatch(r"USER (\d+):(\d+)", runtime[3])
    assert user and int(user[1]) == int(user[2]) == helper_constant("USER_ID") != 0
    command = json.loads(runtime[4].removeprefix("ENTRYPOINT "))
    assert command == ["/usr/local/bin/python", "-I", "-m", "releasenote"]


def test_uv_version_equals_the_one_in_ci() -> None:
    """AC-2."""
    in_ci = re.search(r'^  UV_VERSION: "([\d.]+)"$', read(".github/workflows/ci.yml"), re.M)
    in_image = re.search(r"^FROM ghcr\.io/astral-sh/uv:([\d.]+)@", read("Dockerfile"), re.M)
    assert in_ci and in_image and in_ci[1] == in_image[1]


def test_build_requires_hashes() -> None:
    """AC-2: every build package is pinned with a hash, and uv must check it.

    Without `--no-config`, uv also accepts the hashes in `pyproject.toml`, and a wrong or missing
    entry in the constraints file has no effect (ADR-0018).
    """
    build = stages(read("Dockerfile"))[1]
    every = [line.split()[0] for line in logical_lines(read("Dockerfile"))]
    assert "ARG" not in every and every.count("ENV") == 1
    settings = "UV_PYTHON=/usr/local/bin/python UV_PYTHON_DOWNLOADS=never UV_NO_CACHE=1"
    assert f"ENV {settings}" in build
    commands = [line for line in build if line.startswith("RUN ")]
    assert len(commands) == 2
    assert "uv build --wheel" in commands[0]
    assert "--no-config" in commands[0].split()
    assert "--build-constraint docker/build-constraints.txt --require-hashes" in commands[0]
    assert commands[1].startswith("RUN --network=none uv pip install --no-index --no-deps ")
    lines = logical_lines(read("docker/build-constraints.txt"))
    assert [line for line in lines if not CONSTRAINT.fullmatch(line)] == []
    assert {line.split("==")[0] for line in lines} == BUILD_TOOLS and len(lines) == len(BUILD_TOOLS)


def docker_pins(text: str) -> dict[str, set[str]]:
    """Version pin and hashes of every line in the constraints file."""
    lines = [line.split() for line in logical_lines(text)]
    return {pin: {value.removeprefix("--hash=") for value in hashes} for pin, *hashes in lines}


def uv_pins(text: str) -> dict[str, set[str]]:
    entries = tomllib.loads(text)["tool"]["uv"]["build-constraint-dependencies"]
    return {entry["requirement"]: set(entry["hashes"]) for entry in entries}


def pin_differences(docker: str, pyproject: str) -> set[str]:
    """Pins that differ; the image is no editable installation and needs no `editables`."""
    ours, uvs = docker_pins(docker), uv_pins(pyproject)
    uvs = {pin: hashes for pin, hashes in uvs.items() if not pin.startswith("editables==")}
    return {pin for pin in ours.keys() | uvs.keys() if ours.get(pin) != uvs.get(pin)}


def test_docker_and_uv_use_the_same_build_tools() -> None:
    """ADR-0018: same versions and same hashes in both places; every difference is found."""
    docker, pyproject = read("docker/build-constraints.txt"), read("pyproject.toml")
    assert pin_differences(docker, pyproject) == set()
    assert len(docker_pins(docker)) == len(BUILD_TOOLS)
    pin = next(pin for pin in docker_pins(docker) if pin.startswith("hatchling=="))
    first = sorted(docker_pins(docker)[pin])[0]
    other = "sha256:" + "0" * 64
    assert pin_differences(docker.replace(first, other), pyproject) == {pin}
    assert pin_differences(docker, pyproject.replace(first, other)) == {pin}
    assert pin_differences(docker.replace(pin, "hatchling==0.0.1"), pyproject) == {
        pin,
        "hatchling==0.0.1",
    }


# --- build context (AC-4) -----------------------------------------------------------------


def test_context_allowlist() -> None:
    """AC-4: everything is excluded, then single files are allowed by their full name."""
    first, *rest = logical_lines(read(".dockerignore"))
    assert first == "*"
    assert [line for line in rest if not re.fullmatch(r"!\w[\w./-]*", line)] == []
    allowed = {line[1:] for line in rest}
    modules = {f"src/releasenote/{path.name}" for path in (ROOT / "src/releasenote").glob("*.py")}
    others = {"pyproject.toml", "README.md", "LICENSE", "docker/build-constraints.txt"}
    assert allowed == modules | others, "add a new module to .dockerignore by name"
    assert len(rest) == len(allowed)
    assert all((ROOT / name).is_file() for name in allowed)


def test_package_has_no_files_the_allowlist_would_miss() -> None:
    """AC-4: a subpackage or data file needs a new decision, not a silent gap in the image."""
    found = {
        path.relative_to(ROOT / "src/releasenote").as_posix()
        for path in (ROOT / "src/releasenote").rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    }
    assert all(re.fullmatch(r"\w+\.py", name) for name in found), found


# --- CI and Dependabot (AC-9, AC-10) ------------------------------------------------------


def docker_job() -> str:
    match = re.search(r"^  docker:\n((?:    .*\n|\n)+)", read(".github/workflows/ci.yml"), re.M)
    assert match, "no docker job"
    return match[1]


def test_ci_job() -> None:
    """AC-9: explicit platform, build checks as errors, container tests; no more rights."""
    job = docker_job()
    assert f"    name: {JOB_NAME}\n" in job
    assert "runs-on: ubuntu-latest" in job
    assert "BUILDKIT_DOCKERFILE_CHECK=error=true" in job
    assert "RELEASENOTE_IMAGE: releasenote:ci" in job
    assert "uv run --locked pytest tests/container " in job
    builds = re.findall(r"docker build .*? \.(?= |$)", " ".join(job.split()))
    assert len(builds) == 2 and all("--platform linux/amd64" in line for line in builds)
    forbidden = ("secrets.", "docker login", "docker push", "--push", "continue-on", "if:", "||")
    assert [word for word in forbidden if word in job] == []
    workflow = read(".github/workflows/ci.yml")
    assert "\npermissions:\n  contents: read\n\n" in workflow
    assert len(re.findall(r"^ *permissions *:", workflow, re.M)) == 1


SKIPS = "import pytest\n@pytest.mark.skip\ndef test_a(): pass\ndef test_b(): pytest.skip('x')\n"
SKIPPED_MODULE = "import pytest\npytest.skip('x', allow_module_level=True)\n"


@pytest.mark.parametrize(
    ("test", "image", "code", "summary"),
    [
        (SKIPS, "releasenote:ci", 1, "1 failed, 1 error"),
        (SKIPS, "", 0, "2 skipped"),
        (SKIPPED_MODULE, "releasenote:ci", 2, "1 error"),
        (SKIPPED_MODULE, "", 5, "1 skipped"),
    ],
)
def test_skipped_container_tests_fail_in_ci(
    test: str, image: str, code: int, summary: str, tmp_path: Path
) -> None:
    """AC-9: with RELEASENOTE_IMAGE, the rule of the container tests turns skips into failures."""
    conftest = read("tests/container/conftest.py")
    (tmp_path / "conftest.py").write_text(conftest, encoding="utf-8")
    (tmp_path / "test_x.py").write_text(test, encoding="utf-8")
    command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(tmp_path)]
    done = subprocess.run(  # noqa: S603 - fixed argument list, no shell
        command,
        cwd=tmp_path,
        env={**os.environ, "RELEASENOTE_IMAGE": image},
        capture_output=True,
        timeout=60,
        check=False,
    )
    assert (done.returncode, summary in done.stdout.decode()) == (code, True), done.stdout


def test_no_new_actions_in_the_docker_job() -> None:
    """AC-10: only actions that the other jobs already use, with the same commit."""
    workflow = read(".github/workflows/ci.yml")
    used = set(re.findall(r"uses: (\S+)", docker_job()))
    assert used <= set(re.findall(r"uses: (\S+)", workflow.replace(docker_job(), "")))


def test_dependabot_proposes_base_images() -> None:
    """AC-10."""
    entries = read(".github/dependabot.yml").split("  - package-ecosystem: ")[1:]
    docker = [entry for entry in entries if entry.startswith("docker\n")]
    assert len(docker) == 1
    assert 'dependency-name: "*astral-sh/uv"' in docker[0]
    assert "version-update:semver-minor" in docker[0] and "semver-major" in docker[0]


# --- documentation (AC-11) ----------------------------------------------------------------


def code_blocks(text: str) -> list[tuple[str, str]]:
    return re.findall(r"^```(\w+)\n(.*?)^```$", text, re.M | re.S)


def test_documentation_matches_the_tests() -> None:
    """AC-11: exit codes, image name, platform and memory limit."""
    text = read("docs/docker.md")
    assert 'docker inspect --format "{{.State.OOMKilled}}" NAME' in text
    rows = {int(code) for code in re.findall(r"^\| (\d+) \|", text, re.M)}
    assert rows == {int(code) for code in ExitCode} | {125, 126, 127, 137}
    limit = helper_constant("MEMORY_LIMIT")
    assert set(re.findall(r"--memory(?:-swap)? (\w+)", text)) == {limit}
    image = helper_constant("IMAGE_NAME")
    commands = [
        line
        for _kind, block in code_blocks(text)
        for line in logical_lines(block)
        if "docker " in line
    ]
    builds = [line for line in commands if "docker build " in line]
    runs = [line for line in commands if "docker run " in line]
    assert builds and runs
    assert all(f"--platform linux/amd64 --tag {image} ." in line for line in builds)
    assert all(re.search(rf" {image}( |$|\")", line) for line in runs), runs
    isolation = " ".join([*helper_constant("ISOLATION"), f"--memory {limit} --memory-swap {limit}"])
    assert all(isolation in line for line in runs), runs


def test_windows_commands_are_marked() -> None:
    """AC-11: every Windows block says in its first line that CI does not run it."""
    text = read("docs/docker.md")
    blocks = [block for kind, block in code_blocks(text) if kind in {"powershell", "cmd", "batch"}]
    assert blocks
    assert all(block.startswith("# NOT VERIFIED in CI") for block in blocks)
    assert {kind for kind, _block in code_blocks(text)} <= {"shell", "powershell"}
    # No fence is missed above, for example one that is indented or has no language.
    assert len(re.findall(r"```|~~~", text)) == 2 * len(code_blocks(text))


# Docker starts only after both checks: git log succeeded, and the input is a file (V-10).
CHECKED_INPUT = re.compile(
    r"""# NOT VERIFIED in CI[^\n]*
git log -z --format=%B --output=commits\.bin [^\n]+
if \(\$LASTEXITCODE -ne 0\) \{
    Write-Error "[^"\n]+ Docker was not started\."
\} elseif \(-not \(Test-Path -LiteralPath "\$PWD\\commits\.bin" -PathType Leaf\)\) \{
    Write-Error "[^"\n]+ Docker was not started\."
\} else \{
    (?:cmd /c ')?docker run [^\n]*--mount [^\n]+
\}
"""
)


def test_windows_file_examples_check_the_input_first() -> None:
    """V-10: a missing file, a directory or a failed `git log` stops before Docker starts."""
    blocks = [
        block
        for kind, block in code_blocks(read("docs/docker.md"))
        if kind == "powershell" and "--mount" in block
    ]
    assert len(blocks) == 2
    for block in blocks:
        assert CHECKED_INPUT.fullmatch(block), block
        lines = block.splitlines(keepends=True)
        assert len(lines) == 9
        run = lines[7]
        broken = {
            "no check of git log": [*lines[:2], lines[4].replace("} elseif", "if"), *lines[5:]],
            "no check of the file": [*lines[:4], *lines[6:]],
            "no checks": [*lines[:2], run],
            "Docker first": [*lines[:2], run, *lines[2:7], lines[8]],
            "Docker after a refusal": [*lines[:6], run, *lines[6:]],
            "Docker after the checks": [*lines[:7], lines[8], run],
            "a directory is accepted": [line.replace(" -PathType Leaf", "") for line in lines],
            "checks turned round": [line.replace("-ne 0", "-eq 0") for line in lines],
        }
        for reason, changed in broken.items():
            assert not CHECKED_INPUT.fullmatch("".join(changed)), reason


def test_documentation_topics() -> None:
    """AC-11: every topic of REQ-10."""
    headings = set(re.findall(r"^## (.+)$", read("docs/docker.md"), re.M))
    assert headings >= {
        "Build",
        "Input from stdin",
        "Input from a file",
        "Save the output",
        "Exit codes",
        "Memory",
        "What the image contains",
        "Update the pinned versions",
        "Not verified",
    }
