"""Zip Slip 路徑遍歷與佇列去重路徑拼寫測試。

對標競品：解壓縮時絕不能寫入目標資料夾外；同一檔案以不同路徑拼寫
加入佇列時必須去重。
"""

from __future__ import annotations

import os
import zipfile
from pathlib import Path
from unittest.mock import patch

import pytest

from engine.ffmpeg_engine import FFmpegEngine
from task_queue.queue_manager import QueueManager


# ------------------------------------------------------------------ zip slip
def _make_zip_with_member(tmp_path: Path, member_name: str) -> Path:
    z_path = tmp_path / "evil.zip"
    with zipfile.ZipFile(z_path, "w") as zf:
        zf.writestr(member_name, b"payload")
    return z_path


def test_zip_slip_parent_traversal_blocked(tmp_path: Path):
    """..\\..\\escape.txt must not be extracted outside the temp dir."""
    z_path = _make_zip_with_member(tmp_path, "../../escape.txt")
    engine = FFmpegEngine()

    with patch("engine.ffmpeg_engine.subprocess.Popen") as popen:
        proc = popen.return_value
        proc.returncode = 0
        proc.stderr.readline.side_effect = ["", ""]
        proc.wait.return_value = 0

        stats = engine.run(
            [{"src": str(z_path), "name": z_path.name}],
            {
                "target_formats": ["mp3"],
                "output_folder": str(tmp_path / "out"),
                "delete_after": False,
                "zip_after": False,
            },
            progress_callback=lambda *a: None,
            log_callback=lambda m: None,
            check_cancel=lambda: False,
        )

    # Zip Slip detected -> no files processed, zip task skipped entirely.
    popen.assert_not_called()
    assert stats["ok"] == 0
    assert not (tmp_path / "escape.txt").exists()


def test_zip_normal_member_extracted(tmp_path: Path):
    z_path = _make_zip_with_member(tmp_path, "song.mp3")
    out = tmp_path / "out"
    out.mkdir()
    engine = FFmpegEngine()

    with patch("engine.ffmpeg_engine.subprocess.Popen") as popen:
        proc = popen.return_value
        proc.returncode = 0
        proc.stderr.readline.side_effect = ["", ""]
        proc.wait.return_value = 0

        stats = engine.run(
            [{"src": str(z_path), "name": z_path.name}],
            {
                "target_formats": ["mp3"],
                "output_folder": str(out),
                "delete_after": False,
                "zip_after": False,
            },
            progress_callback=lambda *a: None,
            log_callback=lambda m: None,
            check_cancel=lambda: False,
        )

    # A normal member is extracted and converted to mp3 -> ffmpeg is invoked.
    popen.assert_called()
    assert stats["ok"] == 1
    assert stats["failed"] == 0


# ------------------------------------------------------------------ queue dedup path spellings
def test_queue_dedup_collapses_relative_path_wiggles(tmp_path: Path):
    """C:/x/y.mp3 and C:/x/sub/../y.mp3 are the same file -> dedup."""
    qm = QueueManager()
    real = tmp_path / "song.mp3"
    real.write_bytes(b"ID3" + b"\xff\xfb" * 10)

    assert qm.add(str(real)) is True
    wiggle = str(tmp_path / "sub" / ".." / "song.mp3")
    assert qm.add(wiggle) is False  # same normalized key

    assert len(qm.get_all()) == 1


def test_queue_dedup_collapses_case_on_windows(tmp_path: Path):
    """song.mp3 and SONG.MP3 collapse on Windows (normcase)."""
    qm = QueueManager()
    real = tmp_path / "song.mp3"
    real.write_bytes(b"ID3" + b"\xff\xfb" * 10)

    assert qm.add(str(real)) is True
    assert qm.add(str(real).upper()) is False

    assert len(qm.get_all()) == 1


def test_queue_dedup_different_files_both_added(tmp_path: Path):
    qm = QueueManager()
    a = tmp_path / "song_a.mp3"
    b = tmp_path / "song_b.mp3"
    a.write_bytes(b"ID3" + b"\xff\xfb" * 10)
    b.write_bytes(b"ID3" + b"\xff\xfb" * 10)

    assert qm.add(str(a)) is True
    assert qm.add(str(b)) is True
    assert len(qm.get_all()) == 2


def test_queue_clear_resets_keys(tmp_path: Path):
    qm = QueueManager()
    real = tmp_path / "song.mp3"
    real.write_bytes(b"ID3" + b"\xff\xfb" * 10)
    qm.add(str(real))
    assert len(qm.get_all()) == 1

    qm.clear()
    assert len(qm.get_all()) == 0
    # After clear, the same path can be added again.
    assert qm.add(str(real)) is True
    assert len(qm.get_all()) == 1


def test_queue_add_nonexistent_file_rejected(tmp_path: Path):
    """QueueManager requires the file to exist (it calls os.path.getsize)."""
    qm = QueueManager()
    missing = tmp_path / "does_not_exist.mp3"
    assert qm.add(str(missing)) is False
    assert len(qm.get_all()) == 0
