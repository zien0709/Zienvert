"""FFmpegEngine 行為測試。

測試重點:
- parse_time 時間解析 (parametrized)
- 命令列生成 (mock subprocess.Popen)
- Zip Slip 防護
- 取消機制
- delete_after 與 zip_after 行為
"""
import os
import sys
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch, call

import pytest

from engine.ffmpeg_engine import FFmpegEngine, SUPPORTED_EXTENSIONS


class TestParseTime:
    """測試 parse_time() 靜態方法"""

    @pytest.mark.parametrize("input_str,expected", [
        ("00:00:30.50", 30.50),
        ("00:01:00.00", 60.0),
        ("01:00:00.00", 3600.0),
        ("01:30:45.25", 5445.25),
        ("1:30:45.25", 5445.25),
        ("00:30", 30.0),
        ("30", 30.0),
        ("", 0.0),
        (None, 0.0),
    ])
    def test_parse_time_valid_formats(self, input_str, expected):
        result = FFmpegEngine.parse_time(input_str)
        assert abs(result - expected) < 0.01

    def test_parse_time_invalid_returns_negative(self):
        result = FFmpegEngine.parse_time("invalid")
        assert result == -1.0

    def test_parse_time_edge_cases(self):
        assert FFmpegEngine.parse_time("00:00:00.00") == 0.0
        assert FFmpegEngine.parse_time("99:59:59.99") > 359999.0


class TestFFmpegEngineInit:
    """測試 FFmpegEngine 初始化"""

    def test_init_sets_current_process_to_none(self):
        engine = FFmpegEngine()
        assert engine.current_process is None

    def test_get_exe_returns_path(self):
        exe = FFmpegEngine.get_exe()
        assert isinstance(exe, str)
        assert len(exe) > 0


class TestFFmpegEngineRun:
    """測試 run() 方法的命令列生成"""

    @pytest.fixture
    def mock_popen(self):
        """Mock subprocess.Popen 以捕獲命令列"""
        with patch("engine.ffmpeg_engine.subprocess.Popen") as mock:
            # 模擬成功的 ffmpeg 執行
            process_mock = MagicMock()
            process_mock.returncode = 0
            process_mock.stderr.readline.side_effect = [
                "Duration: 00:01:00.00\n",
                "time=00:00:30.00 speed=1.0x\n",
                "",
            ]
            process_mock.wait.return_value = 0
            mock.return_value = process_mock
            yield mock

    def test_run_basic_conversion(self, tmp_path: Path, mock_popen):
        """測試基本的 MP3 轉檔命令"""
        engine = FFmpegEngine()
        input_file = tmp_path / "input.mp3"
        input_file.write_bytes(b"ID3" + b"\xff\xfb" * 100)

        queue_files = [{"src": str(input_file), "name": "input.mp3"}]
        settings = {
            "target_formats": ["mp3"],
            "output_folder": str(tmp_path),
            "bitrate": "192k",
            "sample_rate": "保留原始",
            "channels": "保留原始",
        }

        progress_calls = []
        log_calls = []

        engine.run(
            queue_files, settings,
            progress_callback=lambda idx, txt: progress_calls.append((idx, txt)),
            log_callback=lambda msg: log_calls.append(msg),
            check_cancel=lambda: False,
        )

        # 驗證 Popen 被呼叫
        assert mock_popen.called
        cmd = mock_popen.call_args[0][0]

        # 驗證命令列包含關鍵參數
        assert "ffmpeg" in cmd[0].lower() or "ffmpeg" in str(cmd[0])
        assert "-y" in cmd  # 覆蓋輸出
        assert "-i" in cmd  # 輸入檔案
        assert str(input_file) in cmd
        assert "-acodec" in cmd
        assert "libmp3lame" in cmd
        assert "-b:a" in cmd
        assert "192k" in cmd

    def test_run_with_audio_filters(self, tmp_path: Path, mock_popen):
        """測試包含音訊濾鏡的命令"""
        engine = FFmpegEngine()
        input_file = tmp_path / "input.mp3"
        input_file.write_bytes(b"ID3" + b"\xff\xfb" * 100)

        queue_files = [{"src": str(input_file), "name": "input.mp3"}]
        settings = {
            "target_formats": ["mp3"],
            "output_folder": str(tmp_path),
            "volume": 1.5,
            "denoise": True,
            "norm": True,
            "speed": 1.2,
            "bitrate": "192k",
        }

        engine.run(
            queue_files, settings,
            progress_callback=lambda *args: None,
            log_callback=lambda msg: None,
            check_cancel=lambda: False,
        )

        cmd = mock_popen.call_args[0][0]
        assert "-filter:a" in cmd
        filter_idx = cmd.index("-filter:a")
        filter_str = cmd[filter_idx + 1]
        assert "volume=1.5" in filter_str
        assert "afftdn" in filter_str
        assert "loudnorm" in filter_str
        assert "atempo=1.2" in filter_str

    def test_run_with_trim(self, tmp_path: Path, mock_popen):
        """測試包含 trim 的命令"""
        engine = FFmpegEngine()
        input_file = tmp_path / "input.mp3"
        input_file.write_bytes(b"ID3" + b"\xff\xfb" * 100)

        queue_files = [{"src": str(input_file), "name": "input.mp3"}]
        settings = {
            "target_formats": ["mp3"],
            "output_folder": str(tmp_path),
            "trim": True,
            "trim_start": "00:00:10",
            "trim_end": "00:00:50",
            "bitrate": "192k",
        }

        engine.run(
            queue_files, settings,
            progress_callback=lambda *args: None,
            log_callback=lambda msg: None,
            check_cancel=lambda: False,
        )

        cmd = mock_popen.call_args[0][0]
        assert "-ss" in cmd
        assert "00:00:10" in cmd
        assert "-to" in cmd
        assert "00:00:50" in cmd

    def test_run_with_metadata(self, tmp_path: Path, mock_popen):
        """測試包含 ID3 metadata 的命令"""
        engine = FFmpegEngine()
        input_file = tmp_path / "input.mp3"
        input_file.write_bytes(b"ID3" + b"\xff\xfb" * 100)

        queue_files = [{"src": str(input_file), "name": "input.mp3"}]
        settings = {
            "target_formats": ["mp3"],
            "output_folder": str(tmp_path),
            "meta_title": "Test Song",
            "meta_artist": "Test Artist",
            "meta_album": "Test Album",
            "bitrate": "192k",
        }

        engine.run(
            queue_files, settings,
            progress_callback=lambda *args: None,
            log_callback=lambda msg: None,
            check_cancel=lambda: False,
        )

        cmd = mock_popen.call_args[0][0]
        assert "-metadata" in cmd
        assert "title=Test Song" in cmd
        assert "artist=Test Artist" in cmd
        assert "album=Test Album" in cmd

    def test_run_multiple_formats(self, tmp_path: Path, mock_popen):
        """測試多格式輸出"""
        engine = FFmpegEngine()
        input_file = tmp_path / "input.mp3"
        input_file.write_bytes(b"ID3" + b"\xff\xfb" * 100)

        queue_files = [{"src": str(input_file), "name": "input.mp3"}]
        settings = {
            "target_formats": ["mp3", "wav", "m4a"],
            "output_folder": str(tmp_path),
            "bitrate": "192k",
        }

        engine.run(
            queue_files, settings,
            progress_callback=lambda *args: None,
            log_callback=lambda msg: None,
            check_cancel=lambda: False,
        )

        # 應該呼叫 3 次 (每個格式一次)
        assert mock_popen.call_count == 3


class TestZipSlipProtection:
    """測試 Zip Slip 攻擊防護"""

    def test_zip_slip_detected(self, tmp_path: Path):
        """確保 Zip Slip 攻擊被攔截"""
        engine = FFmpegEngine()

        # 建立包含 Zip Slip 路徑的惡意 ZIP
        malicious_zip = tmp_path / "malicious.zip"
        with zipfile.ZipFile(malicious_zip, "w") as zf:
            zf.writestr("../../../etc/passwd", "malicious content")

        queue_files = [{"src": str(malicious_zip), "name": "malicious.zip"}]
        settings = {
            "target_formats": ["mp3"],
            "output_folder": str(tmp_path),
        }

        log_calls = []
        engine.run(
            queue_files, settings,
            progress_callback=lambda *args: None,
            log_callback=lambda msg: log_calls.append(msg),
            check_cancel=lambda: False,
        )

        # 應該記錄錯誤訊息
        assert any("Zip Slip" in msg or "攻擊" in msg for msg in log_calls)


class TestCancelMechanism:
    """測試取消機制"""

    def test_cancel_stops_processing(self, tmp_path: Path):
        """確保 check_cancel 回傳 True 時停止處理"""
        engine = FFmpegEngine()
        input_file = tmp_path / "input.mp3"
        input_file.write_bytes(b"ID3" + b"\xff\xfb" * 100)

        queue_files = [
            {"src": str(input_file), "name": "input1.mp3"},
            {"src": str(input_file), "name": "input2.mp3"},
        ]
        settings = {
            "target_formats": ["mp3"],
            "output_folder": str(tmp_path),
            "bitrate": "192k",
        }

        cancel_flag = [False]
        def check_cancel():
            cancel_flag[0] = True  # 第一次呼叫後設為 True
            return cancel_flag[0]

        with patch("engine.ffmpeg_engine.subprocess.Popen") as mock_popen:
            process_mock = MagicMock()
            process_mock.returncode = 0
            process_mock.stderr.readline.side_effect = ["", ""]
            mock_popen.return_value = process_mock

            engine.run(
                queue_files, settings,
                progress_callback=lambda *args: None,
                log_callback=lambda msg: None,
                check_cancel=check_cancel,
            )

        # 應該在第一個檔案前就取消，不呼叫 Popen
        assert mock_popen.call_count == 0


class TestTerminateCurrent:
    """測試 terminate_current() 方法"""

    def test_terminate_current_with_no_process(self):
        engine = FFmpegEngine()
        engine.current_process = None
        # 不應該拋出異常
        engine.terminate_current()

    def test_terminate_current_calls_terminate(self):
        engine = FFmpegEngine()
        mock_process = MagicMock()
        engine.current_process = mock_process
        engine.terminate_current()
        mock_process.terminate.assert_called_once()

