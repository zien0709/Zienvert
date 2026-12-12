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
