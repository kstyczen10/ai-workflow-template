"""Docker commands for the container tests (Spec 003)."""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import uuid
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMAGE = os.environ.get("RELEASENOTE_IMAGE", "")

# tests/test_docker_files.py compares docs/docker.md and the Dockerfile with these values.
IMAGE_NAME = "releasenote"
USER_ID = 10001
MEMORY_LIMIT = "1g"
ISOLATION = (
    "--network",
    "none",
    "--read-only",
    "--cap-drop",
    "ALL",
    "--security-opt",
    "no-new-privileges",
)

PLATFORM = ("--platform", "linux/amd64")
PYTHON = "/usr/local/bin/python"
TIMEOUT = 120  # seconds; only stops a hanging test

Result = tuple[int, bytes, bytes]


def docker(*args: str, data: bytes | None = None, check: bool = True, timeout: int = TIMEOUT):
    """Run the Docker command line. Without Docker this is an error, not a skip."""
    program = shutil.which("docker")
    assert program, "RELEASENOTE_IMAGE is set, but Docker is not available"
    options = {"stdin": subprocess.DEVNULL} if data is None else {"input": data}
    done = subprocess.run(  # noqa: S603 - fixed program, no shell
        [program, *args], capture_output=True, timeout=timeout, check=False, **options
    )
    if check:
        assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
    return done


def run(
    *args: str,
    data: bytes | None = None,
    options: Sequence[str] = (),
    image: str = IMAGE,
    interactive: bool = True,
) -> Result:
    """Run a new container with all restrictions; `-i` only if there is input."""
    stdin = ["-i"] if data is not None and interactive else []
    command = ["run", "--rm", *stdin, *PLATFORM, *ISOLATION, *options, image, *args]
    done = docker(*command, data=data, check=False)
    return done.returncode, done.stdout, done.stderr


def run_python(code: str, *args: str, image: str = IMAGE, options: Sequence[str] = ()) -> str:
    """Run Python code instead of the command; it must succeed."""
    result = run("-I", "-c", code, *args, image=image, options=["--entrypoint", PYTHON, *options])
    assert result[0] == 0, result
    return result[1].decode("utf-8")


def host(*args: str, data: bytes = b"") -> Result:
    """The same command outside the container."""
    done = subprocess.run(  # noqa: S603 - fixed program, no shell
        [sys.executable, "-I", "-m", "releasenote", *args],
        input=data,
        capture_output=True,
        timeout=TIMEOUT,
        check=False,
    )
    return done.returncode, done.stdout, done.stderr


def mount(source: Path, target: str) -> list[str]:
    return ["--mount", f"type=bind,src={source},dst={target},readonly"]


def inspect(name: str) -> dict:
    return json.loads(docker("inspect", name).stdout)[0]


def base_image() -> str:
    """The pinned base image of the runtime stage."""
    return re.findall(r"^FROM (\S+)", (ROOT / "Dockerfile").read_text(encoding="utf-8"), re.M)[-1]


def golden_input() -> bytes:
    """The golden example of Spec 002, read from its test without importing it."""
    tree = ast.parse((ROOT / "tests" / "test_rendering.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and node.targets[0].id == "GOLDEN_MESSAGES":
            return "\0".join(ast.literal_eval(node.value)).encode("utf-8")
    raise AssertionError("no GOLDEN_MESSAGES in tests/test_rendering.py")


@contextmanager
def built(context: Path, dockerfile: Path) -> Iterator[str]:
    """Build a temporary image and remove it afterwards."""
    tag = f"releasenote-test:{uuid.uuid4().hex[:12]}"
    docker("build", *PLATFORM, "--tag", tag, "--file", str(dockerfile), str(context), timeout=300)
    try:
        yield tag
    finally:
        docker("image", "rm", "--force", tag)


@contextmanager
def container(*args: str) -> Iterator[str]:
    """`docker create`, and removal afterwards. Gives the container name."""
    name = f"releasenote-test-{uuid.uuid4().hex[:12]}"
    docker("create", "--name", name, *PLATFORM, *args, timeout=300)
    try:
        yield name
    finally:
        docker("rm", "--force", name)


def filesystem(image: str) -> dict[str, tuple]:
    """Every path in the image with its type, mode, owner, link target, size and hash."""
    entries: dict[str, tuple] = {}
    with container(image) as name, tempfile.TemporaryDirectory() as folder:
        archive = Path(folder) / "image.tar"
        docker("export", "--output", str(archive), name)
        with tarfile.open(archive) as tar:
            for member in tar:
                digest = ""
                if member.isreg():
                    digest = hashlib.sha256(tar.extractfile(member).read()).hexdigest()
                entries["/" + member.name.strip("/")] = (
                    member.type,
                    member.mode,
                    member.uid,
                    member.gid,
                    member.linkname,
                    member.size,
                    digest,
                )
    return entries
