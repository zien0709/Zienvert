"""CLI 結束代碼與錯誤路徑測試（對標競品：CLI 必須用正確退出碼讓腳本可偵測失敗）。

涵蓋:
- dry-run 找到工作時退出碼 0
- 缺少輸入 / 空目錄退出碼非 0
- 轉換成功/失敗/部分失敗的退出碼
- 中止時的退出碼
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from cli import parse_and_run


def test_dry_run_exits_zero_when_work_found(tmp_path: Path, sample_audio_file: Path):
    with patch("cli.FFmpegEngine"):
        code = parse_and_run([str(sample_audio_file), "--dry-run"])
    assert code == 0


def test_missing_input_exits_nonzero(tmp_path: Path, capsys):
    fake = tmp_path / "nope.mp3"
    with patch("cli.FFmpegEngine"):
        code = parse_and_run([str(fake)])
    assert code != 0
    captured = capsys.readouterr()
    assert "❌" in captured.out or "找不到" in captured.out or "Error" in captured.out


def test_empty_directory_exits_nonzero(tmp_path: Path, capsys):
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    with patch("cli.FFmpegEngine"):
        code = parse_and_run([str(empty_dir)])
    assert code != 0


def test_cli_returns_engine_stats_based_exit_code(tmp_path: Path, sample_audio_file: Path):
    """When engine reports failures, CLI should exit non-zero."""
    with patch("cli.FFmpegEngine") as mock_engine:
        instance = mock_engine.return_value
        instance.run.return_value = {"ok": 1, "failed": 2, "skipped": 0, "outputs": [], "cancelled": False}
        code = parse_and_run([str(sample_audio_file), "-f", "mp3"])
    assert code != 0


def test_cli_returns_zero_on_all_success(tmp_path: Path, sample_audio_file: Path):
    with patch("cli.FFmpegEngine") as mock_engine:
        instance = mock_engine.return_value
        instance.run.return_value = {"ok": 3, "failed": 0, "skipped": 0, "outputs": ["a.mp3", "b.mp3", "c.mp3"], "cancelled": False}
        code = parse_and_run([str(sample_audio_file), "-f", "mp3"])
    assert code == 0


def test_cli_returns_nonzero_on_cancelled(tmp_path: Path, sample_audio_file: Path):
    with patch("cli.FFmpegEngine") as mock_engine:
        instance = mock_engine.return_value
        instance.run.return_value = {"ok": 1, "failed": 0, "skipped": 0, "outputs": ["a.mp3"], "cancelled": True}
        code = parse_and_run([str(sample_audio_file), "-f", "mp3"])
    assert code != 0


def test_cli_all_formats_passed_to_engine(tmp_path: Path, sample_audio_file: Path):
    with patch("cli.FFmpegEngine") as mock_engine:
        parse_and_run([str(sample_audio_file), "-f", "mp3,wav,mp4,webm"])
        settings = mock_engine.return_value.run.call_args[0][1]
    assert settings["target_formats"] == ["mp3", "wav", "mp4", "webm"]
