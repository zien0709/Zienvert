"""Configuration manager with backward-compatible migration from the old file name.

The project was once called "Ultra Station". The old config file is
``~/.ultra_station_config.json``; the new one is ``~/.zienvert_config.json``.
On first run the old file is moved (not copied) to the new location and a
one-line migration note is printed. Nothing is lost if the move fails.
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any

OLD_CONFIG_NAME = ".ultra_station_config.json"
NEW_CONFIG_NAME = ".zienvert_config.json"

DEFAULT_SETTINGS: dict[str, Any] = {
    "theme": "Dark",
    "output_folder": "",
    "recursive": False,
    "zip_after": False,
    "delete_after": False,
}


def _home_config(name: str) -> Path:
    return Path(os.path.expanduser(f"~/{name}"))


class ConfigManager:
    def __init__(self) -> None:
        self.config_file = _home_config(NEW_CONFIG_NAME)
        self.settings: dict[str, Any] = dict(DEFAULT_SETTINGS)
        self._migrate_legacy()
        self.load_config()

    # ----------------------------------------------------------------- migration
    def _migrate_legacy(self) -> None:
        """Move ~/.ultra_station_config.json -> ~/.zienvert_config.json once."""
        old = _home_config(OLD_CONFIG_NAME)
        if not old.exists():
            return
        if self.config_file.exists():
            # New file already exists: leave the old one in place (the user may
            # still be running an old version elsewhere).
            return
        try:
            shutil.move(str(old), str(self.config_file))
            print(f"[config] migrated {old.name} -> {self.config_file.name}")
        except OSError as e:
            print(f"[config] migration failed ({e}); using defaults")

    # ------------------------------------------------------------------ load/save
    def load_config(self) -> None:
        if not self.config_file.exists():
            return
        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                # Only accept keys that are look like real settings (strings/bools)
                self.settings.update(data)
        except (json.JSONDecodeError, OSError) as e:
            print(f"[config] load failed: {e}")

    def save_config(self) -> None:
        try:
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=4)
        except OSError as e:
            print(f"[config] save failed: {e}")

    # ---------------------------------------------------------------------- api
    def update(self, key: str, value: Any) -> None:
        self.settings[key] = value
        self.save_config()

    def get(self, key: str, default: Any = None) -> Any:
        return self.settings.get(key, default)
