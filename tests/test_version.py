"""The version is written in one place and every release surface agrees."""
from __future__ import annotations

import re
from pathlib import Path

from version import __version__

ROOT = Path(__file__).resolve().parent.parent


def _tag_for(version: str) -> str:
    """6.2.0b1 -> v6.2.0-beta.1 (PEP 440 beta to readable prerelease tag)."""
    readable = re.sub(r"b(\d+)$", r"-beta.\1", version)
    return f"v{readable}"


def test_pyproject_and_version_module_agree():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, flags=re.M)
    assert match, "pyproject.toml has no project version"
    assert match.group(1) == __version__


def test_release_tag_is_readable():
    assert _tag_for(__version__) == "v6.2.0-beta.1"


def test_readme_names_the_same_version():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"v{__version__}" in readme or _tag_for(__version__) in readme
