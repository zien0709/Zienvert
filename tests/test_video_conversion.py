"""Tests for video conversion in FFmpegEngine."""
from __future__ import annotations

import subprocess
from unittest.mock import MagicMock, patch

import pytest

from engine.ffmpeg_engine import FFmpegEngine, VIDEO_CODECS, RESOLUTION_MAP


@pytest.fixture
def engine():
    return FFmpegEngine()


# ---- format detection ----
def test_mp4_is_video_format(engine):
    assert engine.is_video_format("mp4") is True


def test_mp4_h265_is_video_format(engine):
    assert engine.is_video_format("mp4_h265") is True


def test_webm_is_video_format(engine):
    assert engine.is_video_format("webm") is True


def test_gif_is_video_format(engine):
    assert engine.is_video_format("gif") is True


def test_mp3_is_not_video_format(engine):
    assert engine.is_video_format("mp3") is False


def test_audio_source_is_not_video_source(engine):
    assert engine.is_video_source("song.mp3") is False
    assert engine.is_video_source("movie.mp4") is True
    assert engine.is_video_source("clip.MKV") is True


def test_video_target_skipped_for_audio_source(tmp_path):
    """An MP3 asked for MP4 must be skipped, not handed to ffmpeg to fail."""
    src = tmp_path / "song.mp3"
    src.write_bytes(b"ID3" + b"\xff\xfb" * 50)
    out = tmp_path / "out"
    out.mkdir()

    engine = FFmpegEngine()
    with patch("engine.ffmpeg_engine.subprocess.Popen") as popen:
        # Configure the mock process, so a broken skip (the F22 mutant) ends
        # instead of spinning forever on a MagicMock stderr.readline().
        proc = popen.return_value
        proc.returncode = 0
        proc.stderr.readline.side_effect = ["", ""]
        proc.wait.return_value = 0
        stats = engine.run(
            [{"src": str(src), "name": src.name}],
            {"target_formats": ["mp4"], "output_folder": str(out)},
            progress_callback=lambda *args: None,
            log_callback=lambda message: None,
            check_cancel=lambda: False,
        )

    popen.assert_not_called()
    assert stats["skipped"] == 1
    assert stats["failed"] == 0
    assert stats["ok"] == 0


# ---- video command building ----
@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_build_command_uses_software_codec(mock_exe, engine):
    """H.264 video uses libx264, not a GPU encoder."""
    cmd = engine._build_command("/usr/bin/ffmpeg", "in.mp4", "out.mp4", "mp4", {})
    assert "libx264" in cmd
    assert "nvenc" not in " ".join(cmd).lower()
    assert "h264_cuvid" not in " ".join(cmd).lower()


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_h265_uses_libx265(mock_exe, engine):
    cmd = engine._build_command("/usr/bin/ffmpeg", "in.mp4", "out.mp4", "mp4_h265", {})
    assert "libx265" in cmd


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_webm_uses_vp9(mock_exe, engine):
    cmd = engine._build_command("/usr/bin/ffmpeg", "in.mp4", "out.webm", "webm", {})
    assert "libvpx-vp9" in cmd
    assert "libopus" in cmd


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_gif_strips_audio(mock_exe, engine):
    """GIF has no audio track."""
    cmd = engine._build_command("/usr/bin/ffmpeg", "in.mp4", "out.gif", "gif", {})
    assert "-an" in cmd
    assert "gif" in cmd


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_video_args_no_subtitle_handling(mock_exe, engine):
    """No subtitle burning or extraction."""
    cmd = engine._build_command("/usr/bin/ffmpeg", "in.mp4", "out.mp4", "mp4", {})
    cmd_str = " ".join(cmd)
    assert "-vf subtitles" not in cmd_str
    assert "scodec" not in cmd_str


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_video_resolution_scaling(mock_exe, engine):
    settings = {"video_resolution": "720p"}
    args = engine._video_args("mp4", settings)
    assert "scale=-2:720" in args


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_video_bitrate_override_removes_crf(mock_exe, engine):
    """When user sets explicit bitrate, CRF is removed."""
    settings = {"video_bitrate": "5M"}
    args = engine._video_args("mp4", settings)
    assert "-crf" not in args
    assert "-b:v" in args
    assert "5M" in args


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_strip_audio_flag(mock_exe, engine):
    settings = {"video_strip_audio": True}
    args = engine._video_args("mp4", settings)
    assert "-an" in args


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_h264_default_crf(mock_exe, engine):
    args = engine._video_args("mp4", {})
    assert "23" in args  # CRF 23 for libx264


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_h265_default_crf(mock_exe, engine):
    """H.265 gets its own preset/CRF; it must not silently reuse H.264's."""
    args = engine._video_args("mp4_h265", {})
    assert "-crf" in args
    assert args[args.index("-crf") + 1] == "28"
    assert args[args.index("-preset") + 1] == "medium"


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_even_dimension_floor_for_h264_and_h265(mock_exe, engine):
    """Odd source dimensions break x264/x265; both must get scale=trunc(...)."""
    for fmt in ("mp4", "mp4_h265"):
        args = engine._video_args(fmt, {})
        assert "scale=trunc(iw/2)*2:trunc(ih/2)*2" in args, fmt


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_gif_framerate_limited(mock_exe, engine):
    args = engine._video_args("gif", {})
    assert "-r" in args
    assert "15" in args


# ---- build_command reads input writes output ----
@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_build_command_reads_input_writes_output(mock_exe, engine):
    """The command must contain -i input and output at the end."""
    cmd = engine._build_command("/usr/bin/ffmpeg", "input.mp4", "output.mp4", "mp4", {})
    i_idx = cmd.index("-i")
    assert cmd[i_idx + 1] == "input.mp4"
    assert cmd[-1] == "output.mp4"


# ---- progress parsing still works for video ----
def test_parse_time_for_video():
    assert FFmpegEngine.parse_time("01:30:00") == 5400.0
    assert FFmpegEngine.parse_time("00:05:30") == 330.0
    assert FFmpegEngine.parse_time("90") == 90.0
