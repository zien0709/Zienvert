"""Tests for config migration from ~/.ultra_station_config.json to ~/.zienvert_config.json."""
from __future__ import annotations

import json
import os
from pathlib import Path
from unittest.mock import patch

import pytest


@pytest.fixture
def config_dir(tmp_path):
    """Provide a temporary home directory for config tests."""
    with patch.dict(os.environ, {"HOME": str(tmp_path), "USERPROFILE": str(tmp_path)}):
        with patch("config._home_config", side_effect=lambda name: tmp_path / name):
            yield tmp_path


def test_no_old_file_uses_defaults(config_dir):
    from config import ConfigManager
    mgr = ConfigManager()
    assert mgr.settings["theme"] == "Dark"
    assert mgr.config_file.name == ".zienvert_config.json"


def test_old_file_migrated(config_dir):
    old = config_dir / ".ultra_station_config.json"
    old.write_text(json.dumps({"theme": "Light", "output_folder": "/tmp"}), encoding="utf-8")

    from config import ConfigManager
    mgr = ConfigManager()

    new = config_dir / ".zienvert_config.json"
    assert new.exists()
    assert not old.exists()
    assert mgr.settings["theme"] == "Light"
    assert mgr.settings["output_folder"] == "/tmp"


def test_migration_does_not_overwrite_existing(config_dir):
    """If both old and new exist, the old one is left in place."""
    old = config_dir / ".ultra_station_config.json"
    new = config_dir / ".zienvert_config.json"
    old.write_text(json.dumps({"theme": "Light"}), encoding="utf-8")
    new.write_text(json.dumps({"theme": "Dark"}), encoding="utf-8")

    from config import ConfigManager
    mgr = ConfigManager()

    assert old.exists()  # not moved because new already exists
    assert new.exists()
    assert mgr.settings["theme"] == "Dark"


def test_save_creates_new_file(config_dir):
    from config import ConfigManager
    mgr = ConfigManager()
    mgr.update("theme", "Light")

    new = config_dir / ".zienvert_config.json"
    assert new.exists()
    data = json.loads(new.read_text(encoding="utf-8"))
    assert data["theme"] == "Light"


def test_get_with_default(config_dir):
    from config import ConfigManager
    mgr = ConfigManager()
    assert mgr.get("nonexistent", "fallback") == "fallback"


def test_corrupt_old_file_handled(config_dir):
    """A corrupt old JSON file should not crash the migration."""
    old = config_dir / ".ultra_station_config.json"
    old.write_text("{invalid json", encoding="utf-8")

    from config import ConfigManager
    mgr = ConfigManager()
    # Should still work with defaults
    assert mgr.settings["theme"] == "Dark"


def test_wrong_typed_values_are_ignored(config_dir):
    """A hand-edited file with the wrong type must not corrupt state."""
    new = config_dir / ".zienvert_config.json"
    new.write_text(
        json.dumps({"theme": 123, "recursive": "yes", "unknown_key": "x"}),
        encoding="utf-8",
    )

    from config import ConfigManager
    mgr = ConfigManager()

    assert mgr.settings["theme"] == "Dark"       # int rejected, bool default kept
    assert mgr.settings["recursive"] is False    # str rejected
    assert "unknown_key" not in mgr.settings     # unknown key never merged
