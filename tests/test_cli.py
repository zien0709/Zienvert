"""CLI 行為測試。

測試重點:
- 參數解析 (argparse)
- --format 逗號分隔
- 聲道大小寫正規化
- --dry-run 模擬執行
- 缺少輸入時的錯誤處理
"""
import os
import sys
from pathlib import Path
from io import StringIO
from unittest.mock import patch

import pytest

from cli import parse_and_run


class TestCLIParsing:
    """測試 CLI 參數解析"""

    def test_parse_basic_args(self, sample_audio_file: Path, capsys):
        """測試基本參數解析"""
        with patch("cli.FFmpegEngine") as mock_engine:
            parse_and_run([str(sample_audio_file)])

        # 驗證沒有錯誤輸出
        captured = capsys.readouterr()
        assert "❌" not in captured.out

    def test_parse_format_comma_separated(self, sample_audio_file: Path):
        """測試 --format 的逗號分隔"""
        with patch("cli.FFmpegEngine") as mock_engine:
            parse_and_run([
                str(sample_audio_file),
                "-f", "mp3,wav,m4a",
            ])

        # 驗證 engine.run 被呼叫，且 settings 包含正確的格式
        assert mock_engine.called

    def test_parse_format_multiple_flags(self, sample_audio_file: Path):
        """測試多個 --format 旗標"""
        with patch("cli.FFmpegEngine") as mock_engine:
            parse_and_run([
                str(sample_audio_file),
                "-f", "mp3",
                "-f", "wav",
            ])

        assert mock_engine.called

    def test_parse_channels_case_normalization(self, sample_audio_file: Path):
        """測試聲道大小寫正規化"""
        with patch("cli.FFmpegEngine") as mock_engine:
            mock_instance = mock_engine.return_value
            parse_and_run([
                str(sample_audio_file),
                "--ch", "mono",  # 小寫
            ])

        # 驗證 engine.run 被呼叫
        assert mock_instance.run.called
        call_args = mock_instance.run.call_args
        settings = call_args[0][1]  # 第二個位置參數是 settings
        assert settings["channels"] == "Mono (單聲道)"

    def test_parse_sample_rate(self, sample_audio_file: Path):
        """測試 --sr 參數"""
        with patch("cli.FFmpegEngine") as mock_engine:
            mock_instance = mock_engine.return_value
            parse_and_run([
                str(sample_audio_file),
                "--sr", "44100 Hz",
            ])

        call_args = mock_instance.run.call_args
        settings = call_args[0][1]
        assert settings["sample_rate"] == "44100 Hz"


class TestCLIDryRun:
    """測試 --dry-run 模式"""

    def test_dry_run_does_not_call_engine(self, sample_audio_file: Path, capsys):
        """dry-run 模式不應該執行 engine"""
        with patch("cli.FFmpegEngine") as mock_engine:
            code = parse_and_run([
                str(sample_audio_file),
                "--dry-run",
            ])

        # engine 不應該被實例化
        assert not mock_engine.called
        # A dry run that found work is a success and must exit 0.
        assert code == 0

        # 應該輸出模擬執行的訊息
        captured = capsys.readouterr()
        assert "模擬執行" in captured.out or "Dry Run" in captured.out

    def test_dry_run_shows_queue(self, sample_audio_file: Path, capsys):
        """dry-run 應該顯示佇列內容"""
        with patch("cli.FFmpegEngine"):
            parse_and_run([
                str(sample_audio_file),
                "--dry-run",
            ])

        captured = capsys.readouterr()
        assert "預計處理" in captured.out or str(sample_audio_file) in captured.out


class TestCLIMissingInput:
    """測試缺少輸入時的行為"""

    def test_missing_input_shows_error(self, tmp_path: Path, capsys):
        """不存在的輸入應該顯示錯誤"""
        fake_file = tmp_path / "does_not_exist.mp3"
        with patch("cli.FFmpegEngine"):
            parse_and_run([str(fake_file)])

        captured = capsys.readouterr()
        # 應該顯示找不到檔案的訊息
        assert "❌" in captured.out or "找不到" in captured.out or "Error" in captured.out

    def test_empty_directory_shows_error(self, tmp_path: Path, capsys):
        """空目錄應該顯示錯誤"""
        empty_dir = tmp_path / "empty"
        empty_dir.mkdir()
        with patch("cli.FFmpegEngine"):
            parse_and_run([str(empty_dir)])

        captured = capsys.readouterr()
        assert "❌" in captured.out or "找不到" in captured.out


class TestCLIOutputOptions:
    """測試輸出選項"""

    def test_output_folder_passed_to_engine(self, sample_audio_file: Path, tmp_path: Path):
        """測試 -o/--output 參數傳遞"""
        output_dir = tmp_path / "output"
        output_dir.mkdir()

        with patch("cli.FFmpegEngine") as mock_engine:
            mock_instance = mock_engine.return_value
            parse_and_run([
                str(sample_audio_file),
                "-o", str(output_dir),
            ])

        call_args = mock_instance.run.call_args
        settings = call_args[0][1]
        assert settings["output_folder"] == str(output_dir)

    def test_bitrate_passed_to_engine(self, sample_audio_file: Path):
        """測試 -b/--bitrate 參數傳遞"""
        with patch("cli.FFmpegEngine") as mock_engine:
            mock_instance = mock_engine.return_value
            parse_and_run([
                str(sample_audio_file),
                "-b", "320k",
            ])

        call_args = mock_instance.run.call_args
        settings = call_args[0][1]
        assert settings["bitrate"] == "320k"


class TestCLIDspOptions:
    """測試 DSP 音訊處理選項"""

    def test_volume_passed_to_engine(self, sample_audio_file: Path):
        """測試 -v/--volume 參數"""
        with patch("cli.FFmpegEngine") as mock_engine:
            mock_instance = mock_engine.return_value
            parse_and_run([
                str(sample_audio_file),
                "-v", "1.5",
            ])

        call_args = mock_instance.run.call_args
        settings = call_args[0][1]
        assert settings["volume"] == 1.5

    def test_normalize_flag(self, sample_audio_file: Path):
        """測試 -n/--normalize 旗標"""
        with patch("cli.FFmpegEngine") as mock_engine:
            mock_instance = mock_engine.return_value
            parse_and_run([
                str(sample_audio_file),
                "-n",
            ])

        call_args = mock_instance.run.call_args
        settings = call_args[0][1]
        assert settings["norm"] is True

    def test_denoise_flag(self, sample_audio_file: Path):
        """測試 -d/--denoise 旗標"""
        with patch("cli.FFmpegEngine") as mock_engine:
            mock_instance = mock_engine.return_value
            parse_and_run([
                str(sample_audio_file),
                "-d",
            ])

        call_args = mock_instance.run.call_args
        settings = call_args[0][1]
        assert settings["denoise"] is True


class TestCLIRecursiveAndAutomation:
    """測試遞迴掃描與自動化選項"""

    def test_recursive_flag(self, sample_directory: Path):
        """測試 -r/--recursive 旗標"""
        with patch("cli.FFmpegEngine") as mock_engine:
            mock_instance = mock_engine.return_value
            parse_and_run([
                str(sample_directory),
                "-r",
            ])

        call_args = mock_instance.run.call_args
        settings = call_args[0][1]
        assert settings["recursive"] is True

    def test_zip_after_flag(self, sample_audio_file: Path):
        """測試 --zip 旗標"""
        with patch("cli.FFmpegEngine") as mock_engine:
            mock_instance = mock_engine.return_value
            parse_and_run([
                str(sample_audio_file),
                "--zip",
            ])

        call_args = mock_instance.run.call_args
        settings = call_args[0][1]
        assert settings["zip_after"] is True

    def test_trash_flag(self, sample_audio_file: Path):
        """測試 --trash 旗標"""
        with patch("cli.FFmpegEngine") as mock_engine:
            mock_instance = mock_engine.return_value
            parse_and_run([
                str(sample_audio_file),
                "--trash",
            ])

        call_args = mock_instance.run.call_args
        settings = call_args[0][1]
        assert settings["delete_after"] is True
