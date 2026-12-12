"""QueueManager 行為測試。

測試重點:
- 檔案新增與去重
- 目錄掃描 (遞迴與非遞迴)
- 副檔名過濾
- 檔案大小格式化
- 清除佇列
"""
import os
from pathlib import Path

import pytest

from task_queue.queue_manager import QueueManager


class TestQueueManagerAdd:
    """測試 add() 方法"""

    def test_add_single_file(self, sample_audio_file: Path):
        qm = QueueManager()
        result = qm.add(str(sample_audio_file))
        assert result is True
        assert len(qm.files) == 1
        assert qm.files[0]["src"] == str(sample_audio_file)
        assert qm.files[0]["name"] == "sample.mp3"

    def test_add_duplicate_returns_false(self, sample_audio_file: Path):
        qm = QueueManager()
        qm.add(str(sample_audio_file))
        result = qm.add(str(sample_audio_file))
        assert result is False
        assert len(qm.files) == 1

    def test_add_different_files(self, sample_audio_file: Path, sample_wav_file: Path):
        qm = QueueManager()
        qm.add(str(sample_audio_file))
        qm.add(str(sample_wav_file))
        assert len(qm.files) == 2

    def test_add_nonexistent_file_returns_false(self, tmp_path: Path):
        qm = QueueManager()
        fake_file = tmp_path / "does_not_exist.mp3"
        result = qm.add(str(fake_file))
        assert result is False
        assert len(qm.files) == 0

    def test_file_size_formatted_in_mb(self, sample_audio_file: Path):
        qm = QueueManager()
        qm.add(str(sample_audio_file))
        size_str = qm.files[0]["size"]
        assert size_str.endswith(" MB")
        # 虛擬檔案約 400 bytes = 0.0004 MB
        size_mb = float(size_str.split()[0])
        assert size_mb < 0.01


class TestQueueManagerScan:
    """測試 scan_directory() 方法"""

    def test_scan_directory_non_recursive(self, sample_directory: Path):
        qm = QueueManager()
        qm.scan_directory(str(sample_directory), recursive=False)
        # 根目錄有 song1.mp3, song2.wav (readme.txt 被過濾)
        assert len(qm.files) == 2
        names = {f["name"] for f in qm.files}
        assert "song1.mp3" in names
        assert "song2.wav" in names
        assert "song3.mp3" not in names

    def test_scan_directory_recursive(self, sample_directory: Path):
        qm = QueueManager()
        qm.scan_directory(str(sample_directory), recursive=True)
        # 根目錄 2 個 + 子目錄 2 個 = 4 個
        assert len(qm.files) == 4
        names = {f["name"] for f in qm.files}
        assert "song1.mp3" in names
        assert "song3.mp3" in names
        assert "song4.m4a" in names

    def test_scan_filters_by_extension(self, sample_directory: Path):
        qm = QueueManager()
        qm.scan_directory(str(sample_directory), recursive=True)
        # 確保只有支援的格式被加入
        for f in qm.files:
            ext = os.path.splitext(f["name"])[1].lower()
            assert ext in {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".aac", ".wma",
                          ".webm", ".mp4", ".mkv", ".avi", ".mov", ".flv", ".wmv", ".m4v", ".zip"}


class TestQueueManagerClear:
    """測試 clear() 方法"""

    def test_clear_removes_all_files(self, sample_audio_file: Path, sample_wav_file: Path):
        qm = QueueManager()
        qm.add(str(sample_audio_file))
        qm.add(str(sample_wav_file))
        assert len(qm.files) == 2
        qm.clear()
        assert len(qm.files) == 0


class TestQueueManagerGetAll:
    """測試 get_all() 方法"""

    def test_get_all_returns_list(self, sample_audio_file: Path):
        qm = QueueManager()
        qm.add(str(sample_audio_file))
        result = qm.get_all()
        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0]["src"] == str(sample_audio_file)

    def test_get_all_empty(self):
        qm = QueueManager()
        assert qm.get_all() == []


class TestSupportedExtensions:
    """測試支援的格式常數"""

    def test_supported_extensions_defined(self):
        from engine.ffmpeg_engine import SUPPORTED_EXTENSIONS
        assert isinstance(SUPPORTED_EXTENSIONS, tuple)
        assert len(SUPPORTED_EXTENSIONS) > 0

    def test_common_formats_included(self):
        from engine.ffmpeg_engine import SUPPORTED_EXTENSIONS
        required = {".mp3", ".wav", ".m4a", ".mp4", ".mkv"}
        assert required.issubset(set(SUPPORTED_EXTENSIONS))
