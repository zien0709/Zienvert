"""MSIX 打包腳本。

使用方式:
    python packaging/build_msix.py

輸出:
    dist/Zienvert.msix

依賴:
    - Windows 10 SDK (makeappx.exe)
    - 已建置的 PyInstaller 目錄模式

注意:
    此腳本會呼叫 makeappx.exe，需要 Windows 10 SDK 安裝。
    如果沒有 SDK，可以使用 Visual Studio 的 MSIX Packaging Tool。
"""
import os
import sys
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
MSIX_DIR = ROOT / "packaging" / "msix"


def find_makeappx():
    """尋找 makeappx.exe"""
    # 常見路徑
    paths = [
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Windows Kits" / "10" / "bin" / "10.0.22621.0" / "x64" / "makeappx.exe",
        Path(os.environ.get("ProgramFiles", "")) / "Windows Kits" / "10" / "bin" / "10.0.22621.0" / "x64" / "makeappx.exe",
        Path("C:\\Program Files (x86)\\Windows Kits\\10\\bin\\10.0.19041.0\\x64\\makeappx.exe"),
        Path("C:\\Program Files\\Windows Kits\\10\\bin\\10.0.19041.0\\x64\\makeappx.exe"),
    ]

    for p in paths:
        if p.exists():
            return p

    # 嘗試 PATH
    result = subprocess.run(["where", "makeappx.exe"], capture_output=True, text=True)
    if result.returncode == 0:
        return Path(result.stdout.strip().split("\n")[0])

    return None


def prepare_msix_dir():
    """準備 MSIX 打包目錄"""
    print("📂 準備 MSIX 目錄...")

    # 清除舊的
    if MSIX_DIR.exists():
        shutil.rmtree(MSIX_DIR)
    MSIX_DIR.mkdir(parents=True)

    # 複製 PyInstaller 輸出
    pyinstaller_dir = DIST / "Zienvert"
    if not pyinstaller_dir.exists():
        print(f"❌ 找不到 PyInstaller 輸出: {pyinstaller_dir}")
        print("請先執行: python packaging/build_exe.py")
        sys.exit(1)

    # 複製所有檔案
    for item in pyinstaller_dir.iterdir():
        dest = MSIX_DIR / item.name
        if item.is_dir():
            shutil.copytree(item, dest)
        else:
            shutil.copy2(item, dest)

    # 複製 AppXManifest.xml
    manifest_src = ROOT / "packaging" / "AppXManifest.xml"
    if manifest_src.exists():
        shutil.copy2(manifest_src, MSIX_DIR / "AppXManifest.xml")
    else:
        print(f"⚠️ 找不到 AppXManifest.xml，請建立: {manifest_src}")

    # 複製 Assets
    assets_src = ROOT / "packaging" / "assets"
    if assets_src.exists():
        shutil.copytree(assets_src, MSIX_DIR / "Assets")
    else:
        print(f"⚠️ 找不到 assets 目錄，請建立: {assets_src}")


def build_msix():
    """打包 MSIX"""
    makeappx = find_makeappx()
    if not makeappx:
        print("❌ 找不到 makeappx.exe")
        print("請安裝 Windows 10 SDK 或 Visual Studio")
        print("下載: https://developer.microsoft.com/en-us/windows/downloads/windows-sdk/")
        sys.exit(1)

    print(f"🔧 使用: {makeappx}")

    output = DIST / "Zienvert.msix"
    if output.exists():
        output.unlink()

    cmd = [
        str(makeappx),
        "pack",
        "/d", str(MSIX_DIR),
        "/p", str(output),
        "/o",  # overwrite
    ]

    print(f"執行: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    if result.returncode != 0:
        print(f"❌ makeappx 失敗，代碼: {result.returncode}")
        sys.exit(result.returncode)

    print(f"✅ MSIX 打包完成: {output}")


def main():
    """主函數"""
    print("🚀 Zienvert MSIX 打包工具")
    print("=" * 60)

    prepare_msix_dir()
    build_msix()

    print("\n" + "=" * 60)
    print("🎉 MSIX 打包完成！")
    print(f"   輸出: {DIST / 'Zienvert.msix'}")
    print("\n下一步:")
    print("   1. 簽署 MSIX (使用 signtool.exe)")
    print("   2. 測試安裝: Add-AppxPackage -Path dist\\Zienvert.msix")
    print("   3. 上傳到 Microsoft Store 或發布到 GitHub Releases")


if __name__ == "__main__":
    main()
