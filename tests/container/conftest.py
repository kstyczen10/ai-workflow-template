"""Rules for the container tests (Spec 003 REQ-8). Do not import from this file."""

from __future__ import annotations

import os

import pytest

REQUIRED = bool(os.environ.get("RELEASENOTE_IMAGE"))


def _refuse_skip(report):
    """With RELEASENOTE_IMAGE set, a skipped test is a failure: CI must not pass without it."""
    if REQUIRED and report.outcome == "skipped":
        report.outcome = "failed"
        report.longrepr = f"a container test must not be skipped: {report.longrepr}"
    return report


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport():
    return _refuse_skip((yield))


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_make_collect_report():
    return _refuse_skip((yield))


def pytest_terminal_summary(terminalreporter):
    """Print the measurements that tests recorded with `record_property`."""
    lines = [
        f"{key}: {value}"
        for report in terminalreporter.getreports("passed") + terminalreporter.getreports("failed")
        if getattr(report, "when", None) == "call"
        for key, value in report.user_properties
    ]
    if lines:
        terminalreporter.section("container measurements")
        for line in lines:
            terminalreporter.write_line(line)
