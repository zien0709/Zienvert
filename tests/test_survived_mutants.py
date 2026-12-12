"""測試用來殺死 survived mutants。

這些測試專門針對 mutate.py 報告的 SURVIVED mutants：
- F3: mono channel setting is ignored
- F11: duration is never parsed, progress stays at 0%
- F12: progress is never updated from time=
- F13: source file may be overwritten by output
- C2: speed setting is ignored in CLI
- P2: physical CPU count is always zero
"""
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from engine.ffmpeg_engine import FFmpegEngine
from cli import parse_and_run
from hardware.probe import HardwareProbe


@pytest.fixture
def mock_ffmpeg_exe():
    """Mock get_exe to return a fake path."""
    with patch.object(FFmpegEngine, "get_exe", return_value="/usr/bin/ffmpeg"):
        yield


class TestF3MonoChannel:
    """F3: if "Mono" in ch: → if False:"""

    @pytest.fixture
    def mock_popen(self, mock_ffmpeg_exe):
        with patch("engine.ffmpeg_engine.subprocess.Popen") as mock:
            process_mock = MagicMock()
            process_mock.returncode = 0
            process_mock.stderr.readline.side_effect = ["", ""]
            process_mock.wait.return_value = 0
            mock.return_value = process_mock
            yield mock

    def test_mono_channel_adds_ac1(self, tmp_path: Path, mock_popen):
        """當 channels 設定為 Mono 時，命令列應包含 -ac 1"""
        engine = FFmpegEngine()
        input_file = tmp_path / "input.mp3"
        input_file.write_bytes(b"ID3" + b"\xff\xfb" * 100)

        queue_files = [{"src": str(input_file), "name": "input.mp3"}]
        settings = {
            "target_formats": ["mp3"],
            "output_folder": str(tmp_path),
            "channels": "Mono (單聲道)",
            "bitrate": "192k",
        }

        engine.run(
            queue_files, settings,
            progress_callback=lambda *args: None,
            log_callback=lambda msg: None,
            check_cancel=lambda: False,
        )

        cmd = mock_popen.call_args[0][0]
        assert "-ac" in cmd, "Mono channel should add -ac flag"
        ac_idx = cmd.index("-ac")
        assert cmd[ac_idx + 1] == "1", "Mono should be -ac 1"


class TestF11DurationParsing:
    """F11: if "Duration:" in line: → if False:"""

    @pytest.fixture
    def mock_popen_with_duration(self, mock_ffmpeg_exe):
        with patch("engine.ffmpeg_engine.subprocess.Popen") as mock:
            process_mock = MagicMock()
            process_mock.returncode = 0
            # 模擬 FFmpeg 輸出：先輸出 Duration，再輸出 time=
            process_mock.stderr.readline.side_effect = [
                "  Duration: 00:02:00.00, start: 0.000000, bitrate: 192 kb/s\n",
                "    Stream #0:0: Audio: mp3, 44100 Hz, stereo, fltp, 192 kb/s\n",
                "frame=    0 fps=0.0 q=0.0 size=       0kB time=00:01:00.00 bitrate=   0.0kbits/s speed=1.0x\n",
                "frame=    0 fps=0.0 q=0.0 size=       0kB time=00:02:00.00 bitrate=   0.0kbits/s speed=1.0x\n",
                "",
            ]
            process_mock.wait.return_value = 0
            mock.return_value = process_mock
            yield mock

    def test_progress_calculated_from_duration(self, tmp_path: Path, mock_popen_with_duration):
        """progress 應根據 Duration 和 time= 計算，而非卡在 0%"""
        engine = FFmpegEngine()
        input_file = tmp_path / "input.mp3"
        input_file.write_bytes(b"ID3" + b"\xff\xfb" * 100)

        queue_files = [{"src": str(input_file), "name": "input.mp3"}]
        settings = {
            "target_formats": ["mp3"],
            "output_folder": str(tmp_path),
            "bitrate": "192k",
        }

        progress_calls = []

        def progress_callback(idx, txt):
            progress_calls.append((idx, txt))

        engine.run(
            queue_files, settings,
            progress_callback=progress_callback,
            log_callback=lambda msg: None,
            check_cancel=lambda: False,
        )

        # 應該至少有一次 progress > 0
        assert len(progress_calls) > 0, "progress_callback should be called"
        # 檢查最後一次的 progress 是否 > 0 (接近 100%)
        last_progress = progress_calls[-1][0]
        assert last_progress > 0.4, f"Progress should be > 40%, got {last_progress * 100}%"


class TestF12ProgressUpdate:
    """F12: if "time=" in line and duration_seconds > 0: → if False:"""

    @pytest.fixture
    def mock_popen_with_time(self, mock_ffmpeg_exe):
        with patch("engine.ffmpeg_engine.subprocess.Popen") as mock:
            process_mock = MagicMock()
            process_mock.returncode = 0
            process_mock.stderr.readline.side_effect = [
                "  Duration: 00:01:00.00, start: 0.000000, bitrate: 192 kb/s\n",
                "frame=    0 fps=0.0 q=0.0 size=       0kB time=00:00:30.00 bitrate=   0.0kbits/s speed=1.0x\n",
                "",
            ]
            process_mock.wait.return_value = 0
            mock.return_value = process_mock
            yield mock

    def test_progress_updated_from_time_line(self, tmp_path: Path, mock_popen_with_time):
        """progress 應從 time= 行更新，顯示正確的百分比"""
        engine = FFmpegEngine()
        input_file = tmp_path / "input.mp3"
        input_file.write_bytes(b"ID3" + b"\xff\xfb" * 100)

        queue_files = [{"src": str(input_file), "name": "input.mp3"}]
        settings = {
            "target_formats": ["mp3"],
            "output_folder": str(tmp_path),
            "bitrate": "192k",
        }

        progress_calls = []

        def progress_callback(idx, txt):
            progress_calls.append((idx, txt))

        engine.run(
            queue_files, settings,
            progress_callback=progress_callback,
            log_callback=lambda msg: None,
            check_cancel=lambda: False,
        )

        # 應該有 progress 更新
        assert len(progress_calls) > 0, "progress_callback should be called"
        # 30秒/60秒 = 50%，加上檔案索引 (0/1) = 50%
        # overall_idx = (0/1) + (0.5/1) = 0.5
        last_progress = progress_calls[-1][0]
        assert 0.4 <= last_progress <= 0.6, f"Progress should be ~50%, got {last_progress * 100}%"


class TestF13SourceOverwriteProtection:
    """F13: if os.path.abspath(current_file).lower() == os.path.abspath(final_out_path).lower(): → if False:"""

    @pytest.fixture
    def mock_popen(self, mock_ffmpeg_exe):
        with patch("engine.ffmpeg_engine.subprocess.Popen") as mock:
            process_mock = MagicMock()
            process_mock.returncode = 0
            process_mock.stderr.readline.side_effect = ["", ""]
            process_mock.wait.return_value = 0
            mock.return_value = process_mock
            yield mock

    def test_output_renamed_with_converted_suffix(self, tmp_path: Path, mock_popen):
        """當輸出檔名與輸入相同時，應加上 _converted 後綴（而非 _1）"""
        engine = FFmpegEngine()
        input_file = tmp_path / "test.mp3"
        input_file.write_bytes(b"ID3" + b"\xff\xfb" * 100)

        queue_files = [{"src": str(input_file), "name": "test.mp3"}]
        settings = {
            "target_formats": ["mp3"],
            "output_folder": str(tmp_path),  # 跟輸入同一個資料夾
            "bitrate": "192k",
        }

        engine.run(
            queue_files, settings,
            progress_callback=lambda *args: None,
            log_callback=lambda msg: None,
            check_cancel=lambda: False,
        )

        cmd = mock_popen.call_args[0][0]
        output_path = cmd[-1]  # 最後一個參數是輸出路徑

        # 輸出路徑不應該是 test.mp3
        assert output_path != str(input_file), \
            f"Output path should not be same as input: {output_path}"
        
        # 應該是 test_converted.mp3，而不是 test_1.mp3
        # _1 是 os.path.exists() 檢查的結果
        # _converted 是 input==output 檢查的結果
        assert "test_converted" in output_path, \
            f"Output should have '_converted' suffix (not '_1'), got: {output_path}"


class TestC2CLISpeedSetting:
    """C2: "speed": args.speed, → "speed": 1.0,"""

    def test_speed_passed_to_engine_settings(self, sample_audio_file: Path):
        """CLI 的 -s/--speed 參數應傳遞到 engine.run 的 settings"""
        with patch("cli.FFmpegEngine") as mock_engine:
            mock_instance = mock_engine.return_value
            parse_and_run([
                str(sample_audio_file),
                "-s", "1.5",
            ])

        call_args = mock_instance.run.call_args
        settings = call_args[0][1]
        assert settings["speed"] == 1.5, f"Speed should be 1.5, got {settings['speed']}"


class TestP2PhysicalCPUCount:
    """P2: cores = psutil.cpu_count(logical=False) or psutil.cpu_count(logical=True) → cores = 0"""

    def test_get_cpu_cores_uses_psutil_physical_count(self):
        """get_cpu_cores 應使用 psutil.cpu_count(logical=False)，而非永遠回 0"""
        HardwareProbe.get_cpu_cores.cache_clear()

        # 需要 patch sys.modules 中的 psutil，因為 probe.py 在函數內 import
        mock_psutil = MagicMock()
        mock_psutil.cpu_count.side_effect = lambda logical: 8 if logical else 4

        with patch.dict(sys.modules, {"psutil": mock_psutil}):
            cores = HardwareProbe.get_cpu_cores()
            # 應該是 max(1, 4-1) = 3 (保留 1 個核心)
            assert cores == 3, f"Expected 3 cores (4-1), got {cores}"

    def test_get_cpu_cores_fallback_to_logical(self):
        """當 physical count 為 None 時，應 fallback 到 logical count"""
        HardwareProbe.get_cpu_cores.cache_clear()

        mock_psutil = MagicMock()
        mock_psutil.cpu_count.side_effect = lambda logical: 8 if logical else None

        with patch.dict(sys.modules, {"psutil": mock_psutil}):
            cores = HardwareProbe.get_cpu_cores()
            # 應該是 max(1, 8-1) = 7
            assert cores == 7, f"Expected 7 cores (8-1), got {cores}"
