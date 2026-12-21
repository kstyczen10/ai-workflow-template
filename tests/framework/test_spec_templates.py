"""Structure checks for spec templates, real specs and ADRs (M5).

`validate_feature` implements the rules in specs/README.md. It accepts valid
partially completed features (a Draft with placeholders, only some stages present)
and rejects broken ones. Every real `specs/NNN-*/` directory is validated too.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest
from conftest import ROOT

SPECS = ROOT / "specs"
TEMPLATES = SPECS / "_template"
ADR_DIR = ROOT / "docs" / "adr"

STAGES = ("spec", "plan", "tasks")
TITLES = {"spec": "Spec", "plan": "Plan", "tasks": "Tasks"}
HEADINGS = {
    "spec": [
        "Problem",
        "Goals",
        "Non-goals",
        "Requirements",
        "Acceptance criteria",
        "Edge cases",
        "Open questions",
        "Approval",
    ],
    "plan": ["Approach", "Changes", "Decisions", "Test strategy", "Risks and rollback", "Approval"],
    "tasks": ["Tasks", "Quality gate", "Progress log", "Approval"],
}
ADR_HEADINGS = ["Context", "Decision", "Alternatives considered", "Consequences"]

APPROVED = r"Approved \(\d{4}-\d{2}-\d{2}, [^)]+\)"
STATUS = {
    "spec": re.compile(rf"^(Draft|{APPROVED}|Implemented|Superseded by \S+)$"),
    "plan": re.compile(rf"^(Draft|{APPROVED}|Implemented|Superseded by \S+)$"),
    "tasks": re.compile(rf"^(Draft|{APPROVED}|In progress|Done)$"),
}
FEATURE_DIR = re.compile(r"^(\d{3})-[a-z0-9]+(-[a-z0-9]+)*$")
PLACEHOLDER = re.compile(r"<[^<>\n]+>|\bNNN\b|YYYY-MM-DD")
REQ_DEF = re.compile(r"^- (REQ-\d+):", re.MULTILINE)
AC_DEF = re.compile(r"^- (AC-\d+) \(([^)]*)\):", re.MULTILINE)
TASK = re.compile(r"^- \[([ x])\] (T-\d+) \(([^)]*)\):", re.MULTILINE)
ID = re.compile(r"\b(?:REQ|AC)-\d+\b")
CODE_SPAN = re.compile(r"`[^`\n]+`")
REQ_ID = re.compile(r"^REQ-\d+$")
AC_ID = re.compile(r"^AC-\d+$")
REQ_ID_ANY = re.compile(r"\bREQ-\d+\b")
APPROVAL_RECORD = re.compile(
    r"^- Approved by (?P<who>[^,\n<>]+), (?P<date>\d{4}-\d{2}-\d{2}): \S", re.MULTILINE
)


def field(text: str, name: str) -> str | None:
    match = re.search(rf"^- {name}: (.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else None


def headings(text: str) -> list[str]:
    return re.findall(r"^## (.+)$", text, re.MULTILINE)


def is_approved(status: str | None) -> bool:
    return bool(status) and (status.startswith("Approved (") or status == "Implemented")


def validate_document(stage: str, text: str, feature: str | None) -> list[str]:
    """Check one stage file. `feature` is None for templates."""
    errors = []
    first = text.splitlines()[0] if text else ""
    number = feature[:3] if feature else "NNN"
    if not first.startswith(f"# {TITLES[stage]} {number}: "):
        errors.append(f"{stage}: title must be '# {TITLES[stage]} {number}: <title>'")
    status = field(text, "Status")
    if status is None or not STATUS[stage].match(status):
        errors.append(f"{stage}: invalid status {status!r}")
    expected_feature = feature or "NNN-short-name"
    if field(text, "Feature") != expected_feature:
        errors.append(f"{stage}: Feature line must be {expected_feature!r}")
    if headings(text) != HEADINGS[stage]:
        errors.append(f"{stage}: headings {headings(text)} != {HEADINGS[stage]}")
    prose = CODE_SPAN.sub("", text)  # `releasenote <version>` in code is content
    if feature and status and status != "Draft" and PLACEHOLDER.search(prose):
        errors.append(f"{stage}: template placeholder left in a {status} document")
    if feature and status and status != "Draft":
        errors += check_approval_record(stage, text, status)
    return errors


def check_approval_record(stage: str, text: str, status: str) -> list[str]:
    """A non-Draft document records who approved it and when (a format check only;
    it cannot prove that a human gave the approval)."""
    section = text.split("## Approval", 1)[-1]
    records = [(m["who"].strip(), m["date"]) for m in APPROVAL_RECORD.finditer(section)]
    if not records:
        return [f"{stage}: no 'Approved by <name>, YYYY-MM-DD: <how>' record in Approval"]
    match = re.match(r"^Approved \((\d{4}-\d{2}-\d{2}), ([^)]+)\)$", status)
    if match and (match[2].strip(), match[1]) not in records:
        return [f"{stage}: status {status!r} has no matching approval record"]
    return []


def validate_feature(directory: Path) -> list[str]:
    """Validate one specs/NNN-name/ directory against specs/README.md."""
    errors: list[str] = []
    if not FEATURE_DIR.match(directory.name):
        return [f"invalid feature directory name: {directory.name}"]
    texts = {
        stage: (directory / f"{stage}.md").read_text(encoding="utf-8")
        for stage in STAGES
        if (directory / f"{stage}.md").is_file()
    }
    extra = {p.name for p in directory.iterdir()} - {f"{s}.md" for s in STAGES}
    if extra:
        errors.append(f"unexpected files: {sorted(extra)}")
    if "spec" not in texts:
        return [*errors, "spec.md is required"]
    if "tasks" in texts and "plan" not in texts:
        errors.append("tasks.md requires plan.md")
    for stage, text in texts.items():
        errors += validate_document(stage, text, directory.name)

    spec_status = field(texts["spec"], "Status")
    plan_status = field(texts.get("plan", ""), "Status")
    tasks_status = field(texts.get("tasks", ""), "Status")
    if plan_status not in (None, "Draft") and not is_approved(spec_status):
        errors.append("plan.md beyond Draft requires an approved spec.md")
    if tasks_status not in (None, "Draft") and not is_approved(plan_status):
        errors.append("tasks.md beyond Draft requires an approved plan.md")

    errors += check_traceability(texts, spec_status, plan_status, tasks_status)
    return errors


def refs_of(text: str) -> list[str]:
    return [part.strip() for part in text.split(",") if part.strip()]


def check_traceability(
    texts: dict[str, str],
    spec_status: str | None,
    plan_status: str | None,
    tasks_status: str | None,
) -> list[str]:
    """Requirement, criterion and task links. Drafts may be empty; links must be right."""
    errors: list[str] = []
    requirements = REQ_DEF.findall(texts["spec"])
    if len(requirements) != len(set(requirements)):
        errors.append("duplicate requirement IDs")
    criteria: dict[str, set[str]] = {}
    for ac_id, refs in AC_DEF.findall(texts["spec"]):
        if ac_id in criteria:
            errors.append(f"duplicate acceptance criterion {ac_id}")
        criteria[ac_id] = set()
        if not refs_of(refs):
            errors.append(f"{ac_id} names no requirement")
        for ref in refs_of(refs):
            if not REQ_ID.match(ref):
                errors.append(f"{ac_id} must reference requirements only, not {ref!r}")
            elif ref not in requirements:
                errors.append(f"{ac_id} references unknown {ref}")
            else:
                criteria[ac_id].add(ref)
    if spec_status not in (None, "Draft"):
        if not requirements or not criteria:
            errors.append("a spec beyond Draft needs at least one REQ and one AC")
        covered = set().union(*criteria.values()) if criteria else set()
        for requirement in requirements:
            if requirement not in covered:
                errors.append(f"{requirement} has no acceptance criterion")

    known = set(requirements) | set(criteria)
    for stage in ("plan", "tasks"):
        for ref in sorted(set(ID.findall(texts.get(stage, "")))):
            if ref not in known:
                errors.append(f"{stage}.md references unknown {ref}")
    if plan_status not in (None, "Draft") and not REQ_ID_ANY.search(texts["plan"]):
        errors.append("a plan beyond Draft must name the requirements it serves")

    tasks = TASK.findall(texts.get("tasks", ""))
    task_ids = [task_id for _done, task_id, _refs in tasks]
    if len(task_ids) != len(set(task_ids)):
        errors.append("duplicate task IDs")
    for _done, task_id, refs in tasks:
        cited = refs_of(refs)
        task_reqs = {r for r in cited if REQ_ID.match(r)}
        task_acs = {r for r in cited if AC_ID.match(r)}
        if set(cited) - task_reqs - task_acs:
            errors.append(f"{task_id} cites something other than REQ/AC IDs: {refs!r}")
        if not task_reqs or not task_acs:
            errors.append(f"{task_id} must cite at least one REQ and one AC")
        for ac in sorted(task_acs):
            if ac in criteria and not criteria[ac] & task_reqs:
                errors.append(
                    f"{task_id}: {ac} belongs to {sorted(criteria[ac])}, not the cited REQs"
                )
    if tasks_status not in (None, "Draft") and not tasks:
        errors.append("tasks.md beyond Draft needs at least one task")
    if tasks_status == "Done" and any(done != "x" for done, _id, _refs in tasks):
        errors.append("tasks.md is Done but has unchecked tasks")
    return errors


# --- templates --------------------------------------------------------------------


@pytest.mark.parametrize("stage", STAGES)
def test_template_structure(stage: str) -> None:
    text = (TEMPLATES / f"{stage}.md").read_text(encoding="utf-8")
    assert validate_document(stage, text, None) == []
    assert field(text, "Status") == "Draft"


def test_template_ids_trace() -> None:
    spec = (TEMPLATES / "spec.md").read_text(encoding="utf-8")
    tasks = (TEMPLATES / "tasks.md").read_text(encoding="utf-8")
    assert REQ_DEF.findall(spec) == ["REQ-1"]
    assert AC_DEF.findall(spec) == [("AC-1", "REQ-1")]
    assert TASK.findall(tasks) == [(" ", "T-1", "REQ-1, AC-1")]


def test_template_directory_has_only_stage_files() -> None:
    assert sorted(p.name for p in TEMPLATES.iterdir()) == ["plan.md", "spec.md", "tasks.md"]


# --- real specs -------------------------------------------------------------------


def test_every_real_feature_is_valid() -> None:
    for directory in sorted(SPECS.iterdir()):
        if directory.is_dir() and directory.name != "_template":
            assert validate_feature(directory) == [], directory.name


def test_feature_numbers_are_unique() -> None:
    numbers = [d.name[:3] for d in SPECS.iterdir() if d.is_dir() and FEATURE_DIR.match(d.name)]
    assert len(numbers) == len(set(numbers))


# --- validator: synthetic fixtures ------------------------------------------------


def instantiate(stage: str, feature: str, status: str = "Draft", fill: bool = False) -> str:
    text = (TEMPLATES / f"{stage}.md").read_text(encoding="utf-8")
    text = text.replace("NNN-short-name", feature).replace("NNN", feature[:3])
    text = text.replace("- Status: Draft", f"- Status: {status}")
    if status != "Draft":
        head, _approval = text.split("## Approval", 1)
        text = head + "## Approval\n\n- Approved by owner, 2026-12-21: approved in chat.\n"
    if fill:
        text = text.replace("YYYY-MM-DD", "2026-12-21")
        while PLACEHOLDER.search(text):  # placeholders can be nested
            text = re.sub(r"<[^<>\n]+>", "filled", text)
    return text


APPROVED_STATUS = "Approved (2026-12-21, owner)"


def make_feature(tmp_path: Path, name: str = "001-demo", **stages: tuple[str, bool]) -> Path:
    directory = tmp_path / name
    directory.mkdir()
    for stage, (status, fill) in stages.items():
        (directory / f"{stage}.md").write_text(
            instantiate(stage, name, status, fill), encoding="utf-8"
        )
    return directory


def test_partial_draft_spec_with_placeholders_is_valid(tmp_path: Path) -> None:
    assert validate_feature(make_feature(tmp_path, spec=("Draft", False))) == []


def test_approved_spec_with_draft_plan_is_valid(tmp_path: Path) -> None:
    directory = make_feature(tmp_path, spec=(APPROVED_STATUS, True), plan=("Draft", False))
    assert validate_feature(directory) == []


def test_reopened_spec_with_draft_plan_is_valid(tmp_path: Path) -> None:
    directory = make_feature(tmp_path, spec=("Draft", True), plan=("Draft", True))
    assert validate_feature(directory) == []


def test_complete_feature_is_valid(tmp_path: Path) -> None:
    directory = make_feature(
        tmp_path,
        spec=(APPROVED_STATUS, True),
        plan=(APPROVED_STATUS, True),
        tasks=("In progress", True),
    )
    assert validate_feature(directory) == []


def broken(tmp_path: Path, case: str) -> Path:
    good = {"spec": (APPROVED_STATUS, True), "plan": (APPROVED_STATUS, True)}
    if case == "bad-directory-name":
        return make_feature(tmp_path, "1-Demo", spec=("Draft", False))
    if case == "no-spec":
        return make_feature(tmp_path, plan=("Draft", False))
    if case == "tasks-without-plan":
        return make_feature(tmp_path, spec=(APPROVED_STATUS, True), tasks=("Draft", False))
    if case == "approved-plan-draft-spec":
        return make_feature(tmp_path, spec=("Draft", True), plan=(APPROVED_STATUS, True))
    if case == "active-tasks-draft-plan":
        return make_feature(
            tmp_path, spec=good["spec"], plan=("Draft", True), tasks=("In progress", True)
        )
    directory = make_feature(tmp_path, **good, tasks=("Draft", True))
    spec, tasks = directory / "spec.md", directory / "tasks.md"
    edits = {
        "wrong-feature-line": (spec, "- Feature: 001-demo", "- Feature: 002-other"),
        "missing-heading": (spec, "## Edge cases\n", ""),
        "unknown-status": (spec, APPROVED_STATUS, "Approved"),
        "approved-with-placeholder": (spec, "## Goals\n", "## Goals\n\n<todo>\n"),
        "unknown-requirement": (tasks, "(REQ-1, AC-1)", "(REQ-9, AC-1)"),
        "ac-unknown-requirement": (spec, "- AC-1 (REQ-1)", "- AC-1 (REQ-2)"),
        "duplicate-requirement": (spec, "- REQ-1: filled", "- REQ-1: filled\n- REQ-1: again"),
        "done-with-open-task": (tasks, "- Status: Draft", "- Status: Done"),
        "extra-file": (directory / "notes.md", None, "x"),
        "wrong-title-number": (spec, "# Spec 001:", "# Spec 002:"),
    }
    path, old, new = edits[case]
    if old is None:
        path.write_text(new, encoding="utf-8")
    else:
        text = path.read_text(encoding="utf-8")
        assert old in text, case
        path.write_text(text.replace(old, new, 1), encoding="utf-8")
    return directory


@pytest.mark.parametrize(
    "case",
    [
        "bad-directory-name",
        "no-spec",
        "tasks-without-plan",
        "approved-plan-draft-spec",
        "active-tasks-draft-plan",
        "wrong-feature-line",
        "missing-heading",
        "unknown-status",
        "approved-with-placeholder",
        "unknown-requirement",
        "ac-unknown-requirement",
        "duplicate-requirement",
        "done-with-open-task",
        "extra-file",
        "wrong-title-number",
    ],
)
def test_invalid_feature_is_rejected(tmp_path: Path, case: str) -> None:
    assert validate_feature(broken(tmp_path, case)), case


def test_real_specs_directory_validates_a_copied_feature(tmp_path: Path) -> None:
    """The real-spec test walks specs/; prove it would catch a broken feature there."""
    fake_specs = tmp_path / "specs"
    shutil.copytree(TEMPLATES, fake_specs / "_template")
    bad = broken(fake_specs, "missing-heading")
    assert validate_feature(bad)


# --- ADRs -------------------------------------------------------------------------


def adr_files() -> list[Path]:
    return sorted(ADR_DIR.glob("[0-9][0-9][0-9][0-9]-*.md"))


def test_adr_numbers_are_contiguous_and_unique() -> None:
    numbers = [int(p.name[:4]) for p in adr_files()]
    assert numbers == list(range(1, len(numbers) + 1))


@pytest.mark.parametrize("path", [*adr_files(), ADR_DIR / "TEMPLATE.md"], ids=lambda p: p.name)
def test_adr_structure(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    number = "NNNN" if path.name == "TEMPLATE.md" else path.name[:4]
    assert text.startswith(f"# ADR-{number}: ")
    assert re.search(r"^- Status: (Proposed|Accepted|Superseded by ADR-\d{4})", text, re.M)
    assert headings(text) == ADR_HEADINGS or (
        # ADR-0010 has an extra review follow-up section between Alternatives and Consequences
        [h for h in headings(text) if h in ADR_HEADINGS] == ADR_HEADINGS
    )


# --- PR #7 review: empty approved stages and mismatched traceability --------------

TWO_REQUIREMENTS = (
    "- REQ-1: filled\n- REQ-2: second requirement\n",
    "- AC-1 (REQ-1): filled\n- AC-2 (REQ-2): second criterion\n",
)


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, old
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def approved_feature(tmp_path: Path, tasks_status: str = "Draft") -> Path:
    return make_feature(
        tmp_path,
        spec=(APPROVED_STATUS, True),
        plan=(APPROVED_STATUS, True),
        tasks=(tasks_status, True),
    )


def two_requirement_feature(tmp_path: Path, task_refs: str) -> Path:
    directory = approved_feature(tmp_path)
    spec = directory / "spec.md"
    edit(spec, "- REQ-1: filled\n", TWO_REQUIREMENTS[0])
    edit(spec, "- AC-1 (REQ-1): filled\n", TWO_REQUIREMENTS[1])
    edit(directory / "tasks.md", "(REQ-1, AC-1)", f"({task_refs})")
    return directory


def test_review_case_approved_spec_without_requirements(tmp_path: Path) -> None:
    directory = make_feature(tmp_path, spec=(APPROVED_STATUS, True))
    edit(directory / "spec.md", "- REQ-1: filled\n", "- filled\n")
    edit(directory / "spec.md", "- AC-1 (REQ-1): filled\n", "- filled\n")
    assert "a spec beyond Draft needs at least one REQ and one AC" in validate_feature(directory)


def test_review_case_done_tasks_without_tasks(tmp_path: Path) -> None:
    directory = approved_feature(tmp_path, tasks_status="Done")
    edit(directory / "tasks.md", "- [ ] T-1 (REQ-1, AC-1): filled\n", "- filled\n")
    assert "tasks.md beyond Draft needs at least one task" in validate_feature(directory)


def test_review_case_task_cites_criterion_of_another_requirement(tmp_path: Path) -> None:
    errors = validate_feature(two_requirement_feature(tmp_path, "REQ-1, AC-2"))
    assert any("AC-2 belongs to ['REQ-2']" in error for error in errors), errors


def test_matching_task_traceability_is_valid(tmp_path: Path) -> None:
    assert validate_feature(two_requirement_feature(tmp_path, "REQ-2, AC-2")) == []
    (tmp_path / "b").mkdir()
    assert validate_feature(two_requirement_feature(tmp_path / "b", "REQ-1, REQ-2, AC-1")) == []


@pytest.mark.parametrize(
    ("target", "old", "new", "message"),
    [
        ("spec", "- REQ-1: filled\n", TWO_REQUIREMENTS[0], "REQ-2 has no acceptance criterion"),
        ("spec", "- AC-1 (REQ-1)", "- AC-1 (REQ-1, T-1)", "must reference requirements only"),
        ("spec", "- AC-1 (REQ-1)", "- AC-1 ()", "names no requirement"),
        ("tasks", "(REQ-1, AC-1)", "(REQ-1)", "must cite at least one REQ and one AC"),
        ("tasks", "(REQ-1, AC-1)", "(AC-1)", "must cite at least one REQ and one AC"),
        ("tasks", "(REQ-1, AC-1)", "(REQ-1, AC-1, X-1)", "other than REQ/AC"),
        ("plan", "| REQ-1 |", "| filled |", "must name the requirements it serves"),
        (
            "spec",
            "- Approved by owner, 2026-12-21: approved in chat.",
            "- filled",
            "no 'Approved by",
        ),
        ("spec", "- Approved by owner,", "- Approved by someone,", "no matching approval record"),
    ],
)
def test_review_regressions_rejected(
    tmp_path: Path, target: str, old: str, new: str, message: str
) -> None:
    directory = approved_feature(tmp_path)
    edit(directory / f"{target}.md", old, new)
    errors = validate_feature(directory)
    assert any(message in error for error in errors), errors


def test_valid_partial_drafts_stay_valid(tmp_path: Path) -> None:
    """Drafts may be empty: no REQ/AC, no tasks, placeholders left in place."""
    directory = make_feature(
        tmp_path, spec=(APPROVED_STATUS, True), plan=(APPROVED_STATUS, True), tasks=("Draft", False)
    )
    edit(directory / "tasks.md", "- [ ] T-1 (REQ-1, AC-1): <Small, verifiable step.>\n", "")
    assert validate_feature(directory) == []
    empty_spec = make_feature(tmp_path, "002-empty", spec=("Draft", False))
    edit(empty_spec / "spec.md", "- REQ-1: <One testable requirement.>\n", "")
    edit(empty_spec / "spec.md", "- AC-1 (REQ-1): <Observable check that proves REQ-1.>\n", "")
    assert validate_feature(empty_spec) == []


def test_reopened_spec_requires_downstream_reapproval(tmp_path: Path) -> None:
    """A spec moved back to Draft invalidates an approved plan until it is re-approved."""
    directory = approved_feature(tmp_path)
    edit(directory / "spec.md", f"- Status: {APPROVED_STATUS}", "- Status: Draft")
    errors = validate_feature(directory)
    assert "plan.md beyond Draft requires an approved spec.md" in errors


def test_angle_brackets_inside_code_spans_are_content(tmp_path: Path) -> None:
    """Template placeholders are never in code spans; `<version>` in code is real text."""
    directory = approved_feature(tmp_path)
    edit(directory / "spec.md", "- REQ-1: filled\n", "- REQ-1: prints `releasenote <version>`.\n")
    assert validate_feature(directory) == []
    edit(directory / "spec.md", "`releasenote <version>`", "releasenote <version>")
    assert any("placeholder" in error for error in validate_feature(directory))


def test_templates_keep_placeholders_out_of_code_spans() -> None:
    for path in [*TEMPLATES.glob("*.md"), ADR_DIR / "TEMPLATE.md"]:
        for span in CODE_SPAN.findall(path.read_text(encoding="utf-8")):
            assert not PLACEHOLDER.search(span), (path.name, span)
