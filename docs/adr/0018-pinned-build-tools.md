# ADR-0018: Pinned build tools

- Status: Accepted (by the owner, 2026-12-27)
- Date: 2026-12-27
- Related: M10, ADR-0002, ADR-0015

## Context

`uv sync`, `uv run` and the three commands of the quick start build this project. They download Hatchling and its dependencies and run them with the rights
of the user. `pyproject.toml` had only a lower bound, and `uv.lock` does not list build tools. This was accepted "until releases are published". A
release tag is permanent, so its builds would use tools that nobody has seen yet.

Measured on 2026-12-27 with uv 0.14.0 unless stated otherwise:

- The Docker build already pins six packages with hashes. An editable installation, which `uv sync` makes, needs a seventh one, `editables`.
- uv accepts a missing pin silently. `--require-build-hashes` refuses it, but prints a warning that it is experimental. uv 0.12.16 does not know the
  setting; uv added it in 0.13.0.
- uv 0.12.15 and older cannot read hashes in this setting and stop.
- `uv build --build-constraint FILE --require-hashes` also reads the pins in `pyproject.toml`. If they are correct, uv accepts a package whose entry in
  FILE has a wrong hash or is missing. Two container tests in CI found this on the pull request of this decision. `--no-config` prevents it.
- Dependabot raised the lower bound of Hatchling in PR #3. Its log of 2026-12-27 in another repository made from this template names uv 0.13.7. It has not run
  on a repository with these pins yet.

## Decision

1. `[tool.uv] build-constraint-dependencies` pins the seven build dependencies known today to exact versions and hashes: Hatchling, its five
   dependencies and `editables`.
2. The six packages of the Docker build have the same versions and hashes in both places. A test compares them. A second test, without any
   reference to Docker or the demo, checks the form and the names of the pins, so that a project made from the template keeps it.
3. The Docker build uses `--no-config` and so only its own list, `docker/build-constraints.txt`. Two lists are useful only if each one is checked:
   an error in the Docker list must stop the image build and must not be hidden by the other list. uv still reads `[project]` and `[build-system]`.
4. `required-version = ">=0.12.16"` states the oldest uv version that works.
5. `require-build-hashes` is not switched on while it is experimental. It is used by hand after each update of the pins, with
   uv 0.13.0 or later; uv 0.14.0 is tested and recommended.
6. The lower bound in `[build-system]` stays, because other tools read it. Updates are made by hand ([steps](../quality-gates.md#build-tools)).

## Alternatives considered

- **Upper bound `<2`**: would not have stopped Hatchling 1.30.0 and 1.32.1, which were withdrawn after their release.
- **`hatchling==1.33.0` in `[build-system]`**: does not cover the dependencies and has no hashes.
- **`require-build-hashes = true`**: refuses every new download without a hash, but uv commands print a warning, the option may change, and uv 0.12.16 rejects the setting.
- **Only the six packages of the Docker build**: `editables` would still be downloaded without a pin in every quick start.
- **Hatchling's `dev-mode-dirs`**, to avoid `editables`: tried, and Hatchling still asked for it.
- **Use `pyproject.toml` alone, also for Docker**: one list less, but it changes the Docker build. Possible later.
- **Let the Docker build read both lists**: a wrong or missing entry in the Docker list would stay unnoticed in the image build.
- **Change the container tests so that they break both lists**: they would pass, but hide the same weakness.

## Consequences

- `--no-config` ignores every uv setting, also `required-version`. A setting that the image build needs must be given in the `Dockerfile`. Its uv version is
  pinned there.
- With uv, a new version of a pinned build tool arrives only through a reviewed change. This includes security fixes.
- The list is not a guarantee for the future. If a later Hatchling needs another package, uv downloads it without a pin until the list is updated.
- uv checks the hashes when it downloads build dependencies. According to its documentation, `--require-build-hashes` does not check installed packages and
  wheels built earlier, and does nothing when build isolation is off.
- If Dependabot raises the lower bound in `[build-system]` above the pin, `uv sync` fails (tested by hand), so CI is expected to fail until the pins are
  updated by hand. Whether Dependabot can update the pins itself is not known.
- With an older uv, every uv command stops, also the ones that start the hooks. The hooks are then expected to block
  tool calls until uv is updated (not tried).
- pip and other build tools ignore the pins.
