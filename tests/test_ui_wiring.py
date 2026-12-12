"""Wiring checks that do not need a display server.

The v6.1 tree shipped a UI that could not even be imported: `ui/app.py` asked
for `ui.theme` and `TabSystem`, neither of which existed. These tests make the
import graph and the engine call explicit so that class of breakage cannot come
back silently.
"""
from __future__ import annotations

import importlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _ui_sources():
    return sorted((ROOT / "ui").rglob("*.py"))


def test_ui_uses_absolute_imports():
    for path in _ui_sources():
        text = path.read_text(encoding="utf-8")
        assert "from .." not in text, f"{path}: relative import escapes the ui package"


def test_ui_has_no_dead_tabsystem_name():
    for path in _ui_sources():
        assert "TabSystem" not in path.read_text(encoding="utf-8"), (
            f"{path}: the class is TabSys; TabSystem never existed"
        )


def test_app_calls_engine_run_not_convert():
    source = (ROOT / "ui" / "app.py").read_text(encoding="utf-8")
    assert "self.engine.run(" in source
    assert "engine.convert" not in source


def test_app_creates_the_engine_panel():
    source = (ROOT / "ui" / "app.py").read_text(encoding="utf-8")
    assert "EnginePanel(" in source
    assert "self.engine_panel" in source


def test_ui_modules_import():
    pytest.importorskip("tkinter")
    pytest.importorskip("customtkinter")
    for name in [
        "ui.app",
        "ui.panels",
        "ui.tabs",
        "ui.settings",
    ]:
        importlib.import_module(name)


def test_app_exports_launch_gui():
    pytest.importorskip("tkinter")
    pytest.importorskip("customtkinter")
    module = importlib.import_module("ui.app")
    assert callable(module.launch_gui)
    assert hasattr(module, "ZienvertApp")
