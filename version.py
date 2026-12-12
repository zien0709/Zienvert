"""Single source of truth for the application version.

``pyproject.toml`` and the release tag must name the same version. The beta tag
uses the readable form ``v6.2.0-beta.1`` while PEP 440 spells the same release
``6.2.0b1``; ``tests/test_version.py`` checks that pair.
"""
__version__ = "6.2.0b1"
