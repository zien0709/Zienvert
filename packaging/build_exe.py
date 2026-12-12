"""PyInstaller packaging for Zienvert.

Usage:
    python packaging/build_exe.py

Outputs:
    dist/Zienvert.exe      single-file build
    dist/Zienvert/         one-directory build (Zienvert.exe inside)

Both builds use the same hidden imports and collected package data. CustomTkinter
needs its theme JSON files and tkinterdnd2 needs its tkdnd binaries; PyInstaller's
automatic analysis does not always find them, so they are collected explicitly.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

# Windows consoles often default to cp950/cp1252, which cannot encode the status
# emoji below. Reconfigure before anything is printed so the build never dies on
# a print() call.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
BUILD = ROOT / "build"
ICON = ROOT / "packaging" / "icon.ico"
SEP = os.pathsep


def common_args() -> list[str]:
    args = [
        "main.py",
        "--name",
        "Zienvert",
        "--windowed",
        "--clean",
        "--noconfirm",
        "--collect-all",
        "customtkinter",
        "--collect-all",
        "tkinterdnd2",
        "--collect-all",
        "imageio_ffmpeg",
        "--add-data",
        f"{ROOT / 'README.md'}{SEP}.",
        "--add-data",
        f"{ROOT / 'docs' / 'architecture.zh.md'}{SEP}docs",
        "--hidden-import",
        "engine.ffmpeg_engine",
        "--hidden-import",
        "engine.ai_engine",
        "--hidden-import",
        "task_queue.queue_manager",
        "--hidden-import",
        "hardware.probe",
        "--hidden-import",
        "ui.app",
        "--hidden-import",
        "ui.tabs.tab_basic",
        "--hidden-import",
        "ui.tabs.tab_advanced",
        "--hidden-import",
        "ui.tabs.tab_ai",
        "--hidden-import",
        "ui.tabs.tab_sys",
        "--hidden-import",
        "ui.panels.queue_panel",
        "--hidden-import",
        "ui.panels.engine_panel",
        "--hidden-import",
        "ui.panels.wave_panel",
        "--hidden-import",
        "customtkinter",
        "--hidden-import",
        "tkinterdnd2",
        "--hidden-import",
        "imageio_ffmpeg",
        "--hidden-import",
        "send2trash",
        "--hidden-import",
        "tqdm",
        "--hidden-import",
        "matplotlib",
        "--hidden-import",
        "numpy",
        "--hidden-import",
        "psutil",
        "--hidden-import",
        "pynvml",
    ]
    if ICON.exists():
        args += ["--icon", str(ICON)]
    return args


def clean() -> None:
    for path in (DIST, BUILD):
        if path.exists():
            shutil.rmtree(path)


def build(mode: str) -> None:
    args = [sys.executable, "-m", "PyInstaller", *common_args(), f"--{mode}"]
    print(f"\n▶ PyInstaller ({mode})")
    print("  " + " ".join(args))
    result = subprocess.run(args, cwd=str(ROOT))
    if result.returncode != 0:
        print(f"❌ PyInstaller failed with exit code {result.returncode}")
        sys.exit(result.returncode)


def main() -> None:
    try:
        import PyInstaller

        print(f"✅ PyInstaller {PyInstaller.__version__}")
    except ImportError:
        print("❌ PyInstaller is not installed. Run: pip install \".[build]\"")
        sys.exit(1)

    if not ICON.exists():
        print(f"⚠️ icon not found: {ICON} (building without an icon)")

    print("🧹 Cleaning old build output...")
    clean()

    build("onefile")
    build("onedir")

    exe = DIST / "Zienvert.exe"
    onedir_exe = DIST / "Zienvert" / "Zienvert.exe"
    print("\n" + "=" * 60)
    print("🎉 Build complete")
    for path in (exe, onedir_exe):
        if path.exists():
            print(f"   {path}  ({path.stat().st_size / (1024 * 1024):.1f} MB)")
        else:
            print(f"   MISSING: {path}")
            sys.exit(1)


if __name__ == "__main__":
    main()
