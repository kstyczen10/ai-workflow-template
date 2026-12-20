"""Smoke tests: the package imports and its version metadata is consistent."""

import re
from importlib.metadata import version

import releasenote

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


def test_version_is_semver() -> None:
    assert SEMVER.match(releasenote.__version__)


def test_installed_metadata_matches_package_version() -> None:
    assert version("releasenote") == releasenote.__version__
