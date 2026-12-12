"""PyInstaller 打包腳本。

使用方式:
    python packaging/build_exe.py

輸出:
    dist/zienvert.exe — 單一執行檔
    dist/zienvert/ — 目錄模式 (onedir)

依賴:
    pip install ".[build]"
"""
import os
import sys
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
BUILD = ROOT / "build"

# PyInstaller 選項
PYINSTALLER_ARGS = [
    "main.py",
    "--name", "Zienvert",
    "--windowed",  # Windows GUI 模式
    "--onefile",   # 單一檔案
    "--clean",
    "--noconfirm",
    "--icon", "packaging/icon.ico" if (ROOT / "packaging" / "icon.ico").exists() else "",
    "--add-data", f"{ROOT / 'README.md'};.",
    "--add-data", f"{ROOT / 'docs' / 'architecture.zh.md'};docs",
    "--hidden-import", "engine.ffmpeg_engine",
    "--hidden-import", "engine.ai_engine",
    "--hidden-import", "task_queue.queue_manager",
    "--hidden-import", "hardware.probe",
    "--hidden-import", "ui.app",
    "--hidden-import", "ui.tabs.tab_basic",
    "--hidden-import", "ui.tabs.tab_advanced",
    "--hidden-import", "ui.tabs.tab_ai",
    "--hidden-import", "ui.tabs.tab_sys",
    "--hidden-import", "ui.panels.queue_panel",
    "--hidden-import", "ui.panels.engine_panel",
    "--hidden-import", "ui.panels.wave_panel",
    "--hidden-import", "customtkinter",
    "--hidden-import", "tkinterdnd2",
    "--hidden-import", "imageio_ffmpeg",
    "--hidden-import", "send2trash",
    "--hidden-import", "tqdm",
    "--hidden-import", "matplotlib",
    "--hidden-import", "numpy",
    "--hidden-import", "psutil",
    "--hidden-import", "pynvml",
]


def clean():
    """清除舊的建置產物"""
    if DIST.exists():
        shutil.rmtree(DIST)
    if BUILD.exists():
        shutil.rmtree(BUILD)


def build_onefile():
    """建置單一執行檔"""
    cmd = [sys.executable, "-m", "PyInstaller"] + [arg for arg in PYINSTALLER_ARGS if arg]
    print(f"執行: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=str(ROOT))
    if result.returncode != 0:
        print(f"❌ PyInstaller 失敗，代碼: {result.returncode}")
        sys.exit(result.returncode)
    print(f"✅ 建置完成: {DIST / 'Zienvert.exe'}")


def build_onedir():
    """建置目錄模式"""
    cmd = [sys.executable, "-m", "PyInstaller"] + [
        arg for arg in PYINSTALLER_ARGS if arg
    ]
    # 移除 --onefile，改為 --onedir
    cmd = [arg for arg in cmd if arg != "--onefile"]
    cmd.append("--onedir")
    print(f"執行: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=str(ROOT))
    if result.returncode != 0:
        print(f"❌ PyInstaller 失敗，代碼: {result.returncode}")
        sys.exit(result.returncode)
    print(f"✅ 建置完成: {DIST / 'Zienvert'}")


def main():
    """主函數"""
    print("🚀 Zienvert 打包工具")
    print("=" * 60)

    # 檢查 PyInstaller
    try:
        import PyInstaller
        print(f"✅ PyInstaller {PyInstaller.__version__}")
    except ImportError:
        print("❌ 未安裝 PyInstaller，請執行: pip install pyinstaller")
        sys.exit(1)

    # 清除舊產物
    print("\n🧹 清除舊產物...")
    clean()

    # 建置
    print("\n📦 建置單一執行檔...")
    build_onefile()

    print("\n📦 建置目錄模式...")
    build_onedir()

    print("\n" + "=" * 60)
    print("🎉 所有建置完成！")
    print(f"   單一檔案: {DIST / 'Zienvert.exe'}")
    print(f"   目錄模式: {DIST / 'Zienvert'}")


if __name__ == "__main__":
    main()
