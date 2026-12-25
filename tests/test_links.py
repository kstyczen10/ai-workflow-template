"""Relative links and anchors in all Markdown files point to something that exists."""

from __future__ import annotations

import posixpath
import re
import subprocess
from pathlib import Path, PurePosixPath

import pytest

ROOT = Path(__file__).resolve().parents[1]
INLINE = r"\]\((<[^>\n]+>|[^)\s]+)(?:\s+[\"'(][^\n]*?)?\)"
REFERENCE = r"^ {0,3}\[[^\]]+\]:\s*(<[^>\n]+>|\S+)"
LINK = re.compile(f"{INLINE}|{REFERENCE}", re.M)
FENCE = re.compile(r"^[ \t]*```.*?^[ \t]*```", re.M | re.S)
CODE_SPAN = re.compile(r"`[^`\n]*`")
EXTERNAL = re.compile(r"[a-z][a-z0-9+.-]*:", re.I)


def anchors(text: str) -> set[str]:
    """The anchors GitHub creates for headings; repeated headings get a number."""
    found: dict[str, int] = {}
    result = set()
    for heading in re.findall(r"^#{1,6} (.+?)\s*$", FENCE.sub("", text), re.M):
        plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading).lower()
        slug = re.sub(r"[^\w\- ]", "", plain).replace(" ", "-")
        count = found.get(slug, 0)
        found[slug] = count + 1
        result.add(f"{slug}-{count}" if count else slug)
    return result


def broken_links(root: Path, document: str, listed: set[str]) -> list[str]:
    """Links in `document` to files outside `listed` (exact letter case) or to missing anchors.

    Inline links, also with a title, and reference definitions are checked. HTML links and
    references without a definition are not.
    """
    text = (root / document).read_text(encoding="utf-8")
    folders = {str(parent) for name in listed for parent in PurePosixPath(name).parents}
    broken = []
    for inline, reference in LINK.findall(CODE_SPAN.sub("", FENCE.sub("", text))):
        target = (inline or reference).strip("<>")
        if EXTERNAL.match(target):
            continue
        name, _, anchor = target.partition("#")
        file = posixpath.normpath(posixpath.join(posixpath.dirname(document), name))
        file = file if name else document
        if file not in listed | folders or (
            anchor
            and file.endswith(".md")
            and anchor not in anchors((root / file).read_text(encoding="utf-8"))
        ):
            broken.append(target)
    return broken


def test_links_in_all_documents_resolve() -> None:
    listed = subprocess.run(
        ["git", "ls-files", "-co", "--exclude-standard", "-z"],  # noqa: S607 - git from PATH
        cwd=ROOT, capture_output=True, check=True,
    ).stdout.decode("utf-8").split("\0")  # fmt: skip
    files = {name for name in listed if name and (ROOT / name).is_file()}
    documents = [name for name in files if name.endswith(".md") and "/_template/" not in name]
    assert documents
    broken = {name: broken_links(ROOT, name, files) for name in documents}
    assert {name: links for name, links in broken.items() if links} == {}


@pytest.mark.parametrize(
    ("link", "ok"),
    [
        ("b.md", True),
        ("b.md#one-two-three", True),
        ("b.md#one-two-three-1", True),
        ("#here", True),
        ("https://example.com/x#y", True),
        ('b.md "Title"', True),
        ("sub", True),
        ("sub/c.txt", True),
        ("missing.md", False),
        ("B.md", False),
        ("ignored.md", False),
        ("b.md#missing", False),
        ("b.md#one-two-three-2", False),
        ("b.md#in-a-block", False),
        ("#missing", False),
    ],
)
def test_broken_files_and_anchors_are_reported(tmp_path: Path, link: str, ok: bool) -> None:
    (tmp_path / "b.md").write_text(
        "# One `two` (three)\n## One two three\n```text\n# In a block\n```\n", encoding="utf-8"
    )
    (tmp_path / "ignored.md").write_text("exists, but Git does not list it", encoding="utf-8")
    text = f"# Here\n[x]({link}) and `[y](code.md)`\n"
    (tmp_path / "a.md").write_text(text, encoding="utf-8")
    listed = {"a.md", "b.md", "sub/c.txt"}
    assert broken_links(tmp_path, "a.md", listed) == ([] if ok else [link])


@pytest.mark.parametrize(
    "text",
    ['[x](no.md "T")', "[x]: no.md", "[x](<no.md>)", "[x](<no file.md>)", "[x]: <no file.md>"],
)
def test_other_link_forms_are_checked(tmp_path: Path, text: str) -> None:
    (tmp_path / "a.md").write_text(text + "\n", encoding="utf-8")
    expected = "no file.md" if " file" in text else "no.md"
    assert broken_links(tmp_path, "a.md", {"a.md"}) == [expected]
