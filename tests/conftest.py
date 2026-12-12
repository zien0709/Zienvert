"""測試共用配置與 fixture。

設計原則 (對標 zinc 專案):
- 所有測試使用 UTF-8 編碼，避免 Windows cp950 問題
- 使用 tmp_path 隔離檔案操作
- monkeypatch 隔離環境變數與系統呼叫
- 不依賴 GUI，純行為測試

使用範例:
    def test_example(tmp_path, fake_audio_file):
        # tmp_path: pytest 提供的暫時目錄
        # fake_audio_file: 本模組提供的虛擬音檔路徑
        pass
"""
import os
import sys
from pathlib import Path

import pytest

# 確保測試環境使用 UTF-8
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
os.environ.setdefault("PYTHONUTF8", "1")

# 將專案根目錄加入 sys.path，方便 import
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture
def sample_audio_file(tmp_path: Path) -> Path:
    """建立一個虛擬的 MP3 檔案 (僅有檔頭，無真實音訊)。

    用於測試 queue_manager 與 cli，不實際執行 ffmpeg。
    """
    mp3_file = tmp_path / "sample.mp3"
    # MP3 檔頭: ID3v2 + 幾個 frame
    mp3_file.write_bytes(b"ID3\x03\x00\x00\x00\x00\x00\x00" + b"\xff\xfb\x90\x00" * 100)
    return mp3_file


@pytest.fixture
def sample_wav_file(tmp_path: Path) -> Path:
    """建立一個虛擬的 WAV 檔案。"""
    wav_file = tmp_path / "sample.wav"
    # RIFF header + WAVE format
    wav_file.write_bytes(b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00" +
                         b"\x01\x00\x02\x00\x44\xac\x00\x00\x10\xb1\x02\x00\x04\x00\x10\x00" +
                         b"data\x00\x00\x00\x00")
    return wav_file


@pytest.fixture
def sample_zip_file(tmp_path: Path, sample_audio_file: Path) -> Path:
    """建立一個包含虛擬 MP3 的 ZIP 檔案。"""
    import zipfile
    zip_file = tmp_path / "sample.zip"
    with zipfile.ZipFile(zip_file, "w") as zf:
        zf.write(sample_audio_file, "sample.mp3")
    return zip_file


@pytest.fixture
def sample_directory(tmp_path: Path) -> Path:
    """建立一個包含多個虛擬音檔的目錄結構。"""
    media_dir = tmp_path / "media"
    media_dir.mkdir()

    # 根目錄檔案
    (media_dir / "song1.mp3").write_bytes(b"ID3" + b"\xff\xfb" * 50)
    (media_dir / "song2.wav").write_bytes(b"RIFF" + b"data" * 50)
    (media_dir / "readme.txt").write_text("Not an audio file")

    # 子目錄
    subdir = media_dir / "subfolder"
    subdir.mkdir()
    (subdir / "song3.mp3").write_bytes(b"ID3" + b"\xff\xfb" * 50)
    (subdir / "song4.m4a").write_bytes(b"ftyp" + b"data" * 50)

    return media_dir


@pytest.fixture(autouse=True)
def _isolate_config(monkeypatch, tmp_path: Path):
    """隔離 ConfigManager，避免測試污染使用者的設定檔。

    同時隔離舊設定檔名 (.ultra_station_config.json) 和新設定檔名
    (.zienvert_config.json)，讓 migration 測試能正確執行。
    """
    fake_config = tmp_path / ".test_config.json"
    monkeypatch.setenv("ZIENVERT_CONFIG_PATH", str(fake_config))
    # 同時 monkeypatch os.path.expanduser 讓 ~/.ultra_station_config.json 和
    # ~/.zienvert_config.json 都指向 tmp
    import os
    original_expanduser = os.path.expanduser
    def fake_expanduser(path) -> str:
        # matplotlib and other libraries pass pathlib.Path here, not str.
        # os.path.expanduser accepts any path-like object, so coerce first.
        path = os.fspath(path)
        if isinstance(path, str) and "~" in path and ("ultra_station" in path or "zienvert" in path):
            return str(fake_config)
        return original_expanduser(path)
    monkeypatch.setattr(os.path, "expanduser", fake_expanduser)


@pytest.fixture
def engine() -> "FFmpegEngine":
    """A fresh FFmpegEngine instance for command-building tests."""
    from engine.ffmpeg_engine import FFmpegEngine

    return FFmpegEngine()


@pytest.fixture
def fake_ffmpeg_exe(tmp_path: Path) -> Path:
    """建立一個假的 ffmpeg 執行檔，用於測試命令列生成。

    在 Windows 上建立一個 .bat 檔，在 Linux 上建立 shell script。
    """
    if sys.platform == "win32":
        exe = tmp_path / "ffmpeg.bat"
        exe.write_text("@echo off\necho Duration: 00:01:00.00\necho time=00:00:30.00 speed=1.0x\nexit /b 0\n", encoding="utf-8")
    else:
        exe = tmp_path / "ffmpeg"
        exe.write_text("#!/bin/sh\necho 'Duration: 00:01:00.00'\necho 'time=00:00:30.00 speed=1.0x'\nexit 0\n")
        exe.chmod(0o755)
    return exe
