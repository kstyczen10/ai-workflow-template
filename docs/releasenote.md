# Using `releasenote`

`releasenote` turns [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/)
messages into a Markdown changelog section for the next
[Semantic Versioning](https://semver.org/spec/v2.0.0.html) version. It reads a file or
stdin and writes to stdout. It never runs `git`, changes a file or uses the network.
To run it without a local Python, see [docker.md](docker.md).

## Quick start

Write the commits since the last release to a file, then create the section:

```shell
git log -z --format=%B --output=commits.bin v1.2.3..HEAD
uv run --locked python -m releasenote --current v1.2.3 commits.bin
```

Delete `commits.bin` afterwards; do not commit it.

In a POSIX shell a pipe works too:

```shell
git log -z --format=%B v1.2.3..HEAD | uv run --locked python -m releasenote --current v1.2.3
```

In Windows PowerShell, use the file. PowerShell decodes and rewrites text in a pipe, which
changes line endings and can damage non-ASCII characters.

The output is always UTF-8 with `\n` line endings. To save it, redirect stdout to a file. In
Windows PowerShell 5.1, `>` changes the encoding (usually to UTF-16) and the line endings,
so let `cmd` do it:

```powershell
cmd /c "uv run --locked python -m releasenote --current v1.2.3 commits.bin > section.md"
```

Example output:

```markdown
## [1.3.0] - 2026-12-22

### Added

- **api:** add search

### Fixed

- handle empty input
```

## Options

| Option | Meaning |
|---|---|
| `FILE` | Input file. Without it, or with `-`, stdin is read. Use `./-` for a file named `-`. |
| `--current VERSION` | Required. The current version, with or without one leading `v`. |
| `--date YYYY-MM-DD` | Release date. Default: today in UTC. Give it for repeatable output. |
| `--input-format {nul,lines}` | See below. Default: `nul`. |
| `--strict` | Fail if any message is not a valid Conventional Commits message. |

## Input formats

| Format | Content | Command |
|---|---|---|
| `nul` | Full messages, separated or ended by NUL | `git log -z --format=%B` |
| `lines` | One header per line | `git log --format=%s` |

`lines` cannot see `BREAKING CHANGE` footers, because it has only the first line of each
message. A breaking change marked with `!` is still found.

### Always use `-z`

`git log --format=%B` without `-z` does not mark where a message ends. `releasenote` cannot
recognise this and does not guess. Several commits can then be read as **one** valid
commit:

- `fix: a`, a blank line and `feat!: b` give a patch release that lists only `a`. The
  breaking change is lost.
- `docs: a`, a blank line and `feat: b` give "no release".
- A `BREAKING CHANGE` footer of a later commit can be credited to the first commit, or
  raise the version too far.

There is **no warning**, `--strict` does not help, and the exit code can be 0. If the
section has fewer entries than you expect, check the `-z` first.

## Result

- **Version:** a breaking change raises the major version, `feat` the minor version and
  `fix` the patch version. While the major version is 0, a breaking change raises the
  minor version. Policies: [ADR-0013](adr/0013-releasenote-version-and-parsing-policy.md).
- **Groups:** "Breaking changes", "Added" (`feat`) and "Fixed" (`fix`). Every
  `BREAKING CHANGE` footer is a nested item. Other types are not listed; stderr shows how
  many.
- **Invalid messages** are ignored with a warning on stderr that gives their number and
  the reason. Numbers start at 1 and do not count blank messages. Only the
  first 20 invalid messages are listed, followed by the total. With `--strict` they are
  errors.

| Exit code | Meaning |
|---|---|
| 0 | Release: the section was written |
| 2 | Usage, input, version or output error |
| 3 | No release: no commit changes the version |
| 4 | `--strict` and at least one invalid message |

stdout is empty for 2, 3 and 4, except that it can be incomplete after a write error. If
stderr cannot be written, the diagnostics are lost and the exit code stays the same.

## Limits

- At most 10485760 bytes (10 MiB) and 100000 messages. An extreme input of this size can
  need several hundred MiB of memory.
- Non-blocking input without data is refused ("no data is ready").
- Input must be UTF-8. One leading byte order mark is removed. Byte offsets in errors
  start at 0 and count that mark. UTF-16 files, which Windows PowerShell 5.1 usually
  creates with `>`, are refused.
- Each number of a version is at most 999999999.
- `--current` with a pre-release or build part cannot be raised
  ([ADR-0013](adr/0013-releasenote-version-and-parsing-policy.md)).

## Commit text in Markdown

Commit messages are untrusted text. Markdown and HTML syntax in them is escaped, so it
cannot create links, images, headings, formatting or HTML. Some characters are written as
entities, for example `snake&#95;case`; the rendered page shows them normally. Runs of whitespace, including non-breaking
spaces, become one ordinary space. A fixed list of invisible characters is shown as codes
such as `[U+200B]`. U+200C, U+200D and the emoji selectors U+FE00 to U+FE0F are kept,
because some scripts and emoji need them. The rare kanji variants that use U+E0100 to
U+E01EF show a code after the character.

Escaping cannot stop what a website adds to plain text afterwards. **Review the section
before you publish it**, above all in release notes, which can send notifications:

- Bare URLs, `www.` addresses and e-mail addresses become links. If a URL contains `_`,
  `&`, `~` or another escaped character, GitHub can show the escape (`&#95;`, `&amp;`) in it,
  and the link is wrong.
- On GitHub, `@name` can mention a user, and `#123` or `GH-123` can link to an
  issue.
- On GitHub, `:tada:` becomes an emoji, an entry that starts with `[ ]` or `[x]` becomes a
  checkbox, and text such as `$a$` is shown as maths.
- Some characters that look blank or are invisible, such as U+2800 and U+180B, are kept.

The policies are recorded in [ADR-0014](adr/0014-changelog-rendering-and-cli-policy.md).
