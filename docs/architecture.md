# Architecture

Status: **Approved** (Phase 01, 2026-12-20). Elements are added milestone by
milestone; see [roadmap.md](roadmap.md) for what exists today.

## Native features vs. project conventions

| Label | Meaning |
|---|---|
| **[NATIVE]** | A Claude Code feature (`CLAUDE.md`, `.claude/settings.json`, permissions, hooks, subagents, skills, `.mcp.json`, plan mode). |
| **[CONVENTION]** | A convention of this template (`specs/` layout, Spec-Driven flow, agent roles, ADR format, quality gate levels). |
| **[VERIFY]** | Must be checked against official documentation before implementation. |

## Target repository layout

```
ai-workflow-template/
├── AGENTS.md                    # [CONVENTION] cross-agent instructions, source of truth   (M2)
├── CLAUDE.md                    # [NATIVE] short; first line imports AGENTS.md (verified)  (M2)
├── README.md
├── LICENSE
├── CONTRIBUTING.md              # how to change this repository                            (M9)
├── SECURITY.md                                                                              (M3)
├── pyproject.toml               # project metadata + Ruff, pytest, coverage config          (M0)
├── uv.lock                                                                                  (M0)
├── .pre-commit-config.yaml                                                                  (M1)
├── Dockerfile, .dockerignore    # container image; build context is an allowlist            (M8)
├── docker/                      # pinned build packages with hashes                         (M8)
├── .claude/
│   ├── settings.json            # [NATIVE] permissions (M3) and hook registration (M4)     (M3, M4)
│   ├── agents/                  # [NATIVE] subagents                                        (M6)
│   ├── skills/                  # [NATIVE] skills                                           (M5)
│   └── hooks/                   # [CONVENTION] guard_shell, protect_paths, format_python   (M4)
├── .mcp.example.json            # optional MCP example, inactive by default                 (M9)
├── .github/                     # workflows, PR template, dependabot                        (M1)
├── docs/
│   ├── requirements.md, architecture.md, roadmap.md                                         (M0)
│   ├── quality-gates.md         # local commands, pre-commit, CI jobs, branch protection    (M1)
│   ├── context-engineering.md   # context layers, loading rules, resuming work             (M2)
│   ├── security-model.md        # permission policy, known gaps, verification              (M3)
│   ├── mcp.md                   # optional MCP: data, trust, how to start the example      (M9)
│   ├── customization.md         # how to adapt the template to another project             (M9)
│   ├── verification.md          # manual scenarios and their results                       (M9, M10)
│   ├── adr/                     # Architecture Decision Records                             (M0+)
│   ├── reports/                 # [CONVENTION] milestone reports + LATEST.md (ADR-0006)     (M0+)
│   └── ...                      # workflow, context engineering, security model, agents     (M2+)
├── specs/                       # [CONVENTION] Spec-Driven Development                      (M5)
├── src/releasenote/             # demo application (src layout)                             (M0, M7)
└── tests/
    ├── test_*.py                # demo application, instructions, settings, documents       (M0+)
    ├── container/               # tests of the container image, only in CI                  (M8)
    └── framework/               # tests of hooks and configuration                          (M4)
```

Key layout decisions:

- **`src/` layout** prevents accidental imports from the working directory.
- **Hooks are Python scripts**, not shell scripts: one implementation for
  Windows, Linux and macOS, unit-testable with pytest. They are registered in exec
  form through `uv run --offline --no-sync` ([ADR-0010](adr/0010-claude-code-hooks.md)).
- **No `Makefile`**: commands are invoked as `uv run ...` and listed in
  `AGENTS.md` and the README.
- **MCP is an example file**, not an active `.mcp.json`, so cloning the template
  does not configure any external server ([mcp.md](mcp.md), [ADR-0016](adr/0016-optional-mcp-policy.md)).

## Demo application `releasenote`

Built in M7 through specs `001-commits-semver` and `002-changelog-cli`
([ADR-0003](adr/0003-demo-application-releasenote.md)). The core is pure functions
with no I/O; only the CLI of Spec 002 reads input and writes output.

| Module | Spec | Purpose |
|---|---|---|
| `src/releasenote/commits.py` | 001 | Parse one Conventional Commits message; analyse a list into a release level |
| `src/releasenote/version.py` | 001 | Parse, format and bump Semantic Versioning versions |
| `src/releasenote/messages.py` | 002 | Decode the input bytes and split them into messages (pure) |
| `src/releasenote/rendering.py` | 002 | Escape commit text and render the Markdown section (pure) |
| `src/releasenote/cli.py`, `__main__.py` | 002 | The command: options, reading, clock, diagnostics, writing, exit codes |
| `scripts/check_coverage.py` | 001 | Enforce line and branch coverage separately (CI) |

Rules that come from the official specifications and the deliberate restrictions
of this application are kept apart: see
[ADR-0013](adr/0013-releasenote-version-and-parsing-policy.md) (parsing and versions),
[ADR-0014](adr/0014-changelog-rendering-and-cli-policy.md) (changelog and command) and
the source labels in the two specs.

The container image (M8, spec `003-docker-image`) adds only the installed package to a pinned
Python base image and runs as a non-root user: [docker.md](docker.md),
[ADR-0015](adr/0015-container-image-policy.md).

## Agent roles

See [ADR-0004](adr/0004-agent-role-model.md). Summary:

| Role | Implementation |
|---|---|
| Architect | Main session in plan mode + `write-spec` / `write-adr` skills |
| Developer | Main session |
| QA Engineer | Subagent `qa-engineer` (read-only; proposes tests as text, [ADR-0012](adr/0012-read-only-reviewer-subagents.md)) |
| Security Reviewer | Subagent `security-reviewer` (read-only tools) |
| Code Reviewer | Subagent `code-reviewer` (read-only tools) |

The three subagents have only Read, Grep and Glob and review a scoped packet
built by `.claude/review/build_packet.py`; see [agents.md](agents.md).

AI reviews are recommendations, never blocking gates. Agents never call other
agents; the human or the main session decides when a reviewer runs.

## Context management strategy

1. **Always-loaded layer, kept minimal**: `CLAUDE.md` importing `AGENTS.md`
   (commands, conventions, structure, prohibitions; no tutorials).
   Verified in M2: Claude Code reads `AGENTS.md` by itself only when no
   `CLAUDE.md` exists, so `CLAUDE.md` starts with an `@AGENTS.md` import
   (see [context-engineering.md](context-engineering.md) and ADR-0008).
2. **On-demand layer**: `docs/` and `specs/NNN-*/`. `AGENTS.md` contains an index
   ("when doing X, read Y").
3. **Procedural layer**: skills load full instructions only when invoked.
4. **Isolation**: reviews and QA analysis run in subagents; only their reports
   return to the main session.
5. **Session hygiene**: one spec per session; `tasks.md` acts as external
   progress memory so a fresh session can resume without chat history.
6. **Exclusions**: `deny` rules for reading `.env*`, virtual environments and
   build artifacts, to protect secrets and save tokens.

## Security and approval model

See [ADR-0005](adr/0005-security-and-approval-model.md). Layers:
committed permission rules, guard hooks, and isolation via containers.
Human approval is required for spec approval, plan approval, every commit and
push, and every merge. Agents never merge.

## Git workflow

- GitHub Flow: protected `main`, short-lived branches `feat/`, `fix/`, `docs/`,
  `chore/`, `ci/`.
- Conventional Commits; squash merge.
- Pull request template with spec link, quality gate checklist, AI assistance
  disclosure and verification steps (M1).
- Branch protection and required checks are configured in GitHub settings,
  not in the repository; documented as a manual step.

## Quality gates

| Level | When | What | Blocking |
|---|---|---|---|
| L0 Hooks | During agent work | Format edited Python file, shell guard, path protection (M4) | Yes (guards) |
| L1 pre-commit | `git commit` | Ruff, secret scan, YAML/TOML checks | Yes |
| L2 CI | Pull request | Ruff, pytest + coverage, Windows/Linux x 3.12/3.13 matrix, Docker build, secret scan | Yes |
| L3 AI review | Before pull request | `code-reviewer`, `security-reviewer` | No (advisory) |
| L4 Human | Merge | Review and approval | Yes |
