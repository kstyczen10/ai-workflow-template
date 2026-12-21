"""Parser, validator and sanitiser for reviewer subagent reports (M6, ADR-0012).

`validate(text, packet=None)` returns a list of errors; an empty list means the
report follows the structure in `.claude/agents/*.md`. It checks structure and
consistency, not whether the findings are correct.

`sanitize(text)` removes local paths, e-mail addresses and token-like strings
before a report is recorded in the repository; `unsanitized(text)` lists what
would still need removing.
"""

from __future__ import annotations

import re

AGENT_NAMES = ("code-reviewer", "security-reviewer", "qa-engineer")
SEVERITIES = ("critical", "high", "medium", "low", "info")
CATEGORIES = ("correctness", "security", "tests", "maintainability", "documentation", "process")
VERIFICATIONS = ("Verified", "Assumed", "NOT VERIFIED")
COVERAGES = ("complete", "incomplete")
VERDICTS = ("blocking-findings", "no-blocking-findings", "incomplete")
HEADER_FIELDS = ("Packet", "Coverage", "Not reviewed", "Verdict", "Findings")
FINDING_FIELDS = ("Severity", "Category", "Location", "Evidence", "Recommendation", "Verification")

HEADER = re.compile(r"^## Review: (?P<agent>\S+)[ \t]*$", re.MULTILINE)
FINDING = re.compile(r"^### (?P<id>F-\d+): (?P<title>\S.*)$", re.MULTILINE)
FIELD = re.compile(r"^- (?P<key>[A-Z][A-Za-z ]+): (?P<value>.*\S)[ \t]*$")
COUNTS = re.compile(
    r"^(?P<critical>\d+) critical, (?P<high>\d+) high, (?P<medium>\d+) medium, "
    r"(?P<low>\d+) low, (?P<info>\d+) info$"
)
LOCATION = re.compile(r"^`?(?P<path>[^\s`:][^\s`]*?)`?:(?P<start>\d+)(?:-(?P<end>\d+))?$")


def _fields(block: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in block.splitlines():
        match = FIELD.match(line.strip())
        if match and match["key"] not in fields:
            fields[match["key"]] = match["value"].strip()
    return fields


def parse(text: str) -> dict:
    """Split a report into header fields and findings (no validation)."""
    header = HEADER.search(text)
    if not header:
        return {"agent": None, "header": {}, "findings": [], "no_findings": False}
    body = text[header.end() :]
    parts = FINDING.split(body)
    findings = []
    for index in range(1, len(parts) - 2, 3):
        findings.append(
            {"id": parts[index], "title": parts[index + 1], **_fields(parts[index + 2])}
        )
    return {
        "agent": header["agent"],
        "header": _fields(parts[0]),
        "findings": findings,
        "no_findings": "No findings." in parts[0],
    }


def validate(text: str, packet: dict | None = None) -> list[str]:
    report = parse(text)
    errors: list[str] = []
    if report["agent"] is None:
        return ["missing '## Review: <agent>' header"]
    if report["agent"] not in AGENT_NAMES:
        errors.append(f"unknown agent {report['agent']!r}")
    header = report["header"]
    missing = [key for key in HEADER_FIELDS if key not in header]
    if missing:
        return [*errors, f"missing header fields: {missing}"]

    coverage, verdict = header["Coverage"], header["Verdict"]
    not_reviewed = header["Not reviewed"]
    if coverage not in COVERAGES:
        errors.append(f"invalid coverage {coverage!r}")
    if verdict not in VERDICTS:
        errors.append(f"invalid verdict {verdict!r}")
    if coverage == "complete" and not_reviewed.casefold() != "none":
        errors.append("coverage complete but 'Not reviewed' is not 'none'")
    if coverage == "incomplete" and not_reviewed.casefold() == "none":
        errors.append("coverage incomplete but 'Not reviewed' is 'none'")

    counts = COUNTS.match(header["Findings"])
    if not counts:
        errors.append(f"invalid findings count line {header['Findings']!r}")

    findings = report["findings"]
    if not findings and not report["no_findings"]:
        errors.append("no findings and no 'No findings.' line")
    if findings and report["no_findings"]:
        errors.append("'No findings.' with findings present")
    actual = dict.fromkeys(SEVERITIES, 0)
    for number, finding in enumerate(findings, start=1):
        label = finding["id"]
        if label != f"F-{number}":
            errors.append(f"finding {label} out of sequence (expected F-{number})")
        absent = [key for key in FINDING_FIELDS if key not in finding]
        if absent:
            errors.append(f"{label}: missing fields {absent}")
            continue
        if finding["Severity"] not in SEVERITIES:
            errors.append(f"{label}: invalid severity {finding['Severity']!r}")
        else:
            actual[finding["Severity"]] += 1
        if finding["Category"] not in CATEGORIES:
            errors.append(f"{label}: invalid category {finding['Category']!r}")
        if finding["Verification"] not in VERIFICATIONS:
            errors.append(f"{label}: invalid verification {finding['Verification']!r}")
        for part in finding["Location"].split(","):  # one or more locations
            location = LOCATION.match(part.strip())
            if not location:
                errors.append(f"{label}: invalid location {part.strip()!r}")
            elif location["end"] and int(location["end"]) < int(location["start"]):
                errors.append(f"{label}: location range ends before it starts")
    if counts and {k: int(v) for k, v in counts.groupdict().items()} != actual:
        errors.append(f"findings count {header['Findings']!r} does not match {actual}")

    blocking = actual["critical"] + actual["high"] > 0
    if blocking and verdict != "blocking-findings":
        errors.append("critical or high finding present: verdict must be blocking-findings")
    if not blocking and verdict == "blocking-findings":
        errors.append("blocking-findings without a critical or high finding")
    if not blocking and coverage == "incomplete" and verdict != "incomplete":
        errors.append("coverage incomplete without blocking findings: verdict must be incomplete")
    if not blocking and coverage == "complete" and verdict == "incomplete":
        errors.append("verdict incomplete but coverage complete")

    if packet is not None:
        if packet.get("coverage") == "incomplete" and coverage != "incomplete":
            errors.append("packet coverage is incomplete but the report says complete")
        for path in packet.get("excluded", []):
            if path not in not_reviewed:
                errors.append(f"excluded path {path!r} missing from 'Not reviewed'")
    return errors


# --- sanitising recorded reports ---------------------------------------------------

LOCAL_PATH = re.compile(r"(?i)(?:[a-z]:[\\/]|/(?:[a-z]/)?(?:users|home|tmp)/|\\\\)[^\s`'\")\]]*")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
TOKEN = re.compile(
    r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|sk-[A-Za-z0-9_-]{20,}"
    r"|AKIA[0-9A-Z]{16}|xox[abpr]-[A-Za-z0-9-]{10,}|[A-Fa-f0-9]{40,}|[A-Za-z0-9+/]{48,}={0,2})"
)
PRIVATE_KEY = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")
REPLACEMENTS = (
    (PRIVATE_KEY, "[REDACTED-KEY]"),
    (TOKEN, "[REDACTED-TOKEN]"),
    (EMAIL, "[REDACTED-EMAIL]"),
    (LOCAL_PATH, "<local-path>"),
)


def sanitize(text: str) -> str:
    for pattern, replacement in REPLACEMENTS:
        text = pattern.sub(replacement, text)
    return text


def unsanitized(text: str) -> list[str]:
    return [match.group(0) for pattern, _ in REPLACEMENTS for match in pattern.finditer(text)]
