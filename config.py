"""Configuration manager with backward-compatible migration from the old file name.

The project was once called "Ultra Station". The old config file is
``~/.ultra_station_config.json``; the new one is ``~/.zienvert_config.json``.
On first run the old file is moved (not copied) to the new location and a
one-line migration note is printed. Nothing is lost if the move fails.

Saving is atomic (write a temp file, then os.replace) so a crash mid-write
never corrupts the live config. Loading only accepts known keys whose value
has the same type as the default; junk is ignored rather than merged in.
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
                # Typed merge: only accept keys that are in DEFAULT_SETTINGS and whose
                # value matches the expected type. Anything else is silently ignored,
                # which keeps a hand-edited or future-version file from corrupting state.
                for key, default in DEFAULT_SETTINGS.items():
                    if key in data and isinstance(data[key], type(default)):
                        self.settings[key] = data[key]
        except (json.JSONDecodeError, OSError) as e:
            print(f"[config] load failed: {e}")

    def save_config(self) -> None:
        """Write to a temp file, then atomically replace the live one.

        A crash between the write and the replace leaves the live file untouched.
        """
        try:
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self.config_file.with_suffix(".json.tmp")
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=4)
            os.replace(tmp_path, self.config_file)
        except OSError as e:
            print(f"[config] save failed: {e}")

    # ---------------------------------------------------------------------- api
    def update(self, key: str, value: Any) -> None:
        self.settings[key] = value
        self.save_config()

    def get(self, key: str, default: Any = None) -> Any:
        return self.settings.get(key, default)
