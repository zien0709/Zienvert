"""atempo 連鎖與 ffmpeg_engine 靜態方法單元測試。

對標競品：變速處理在超出 [0.5, 2.0] 時必須正確串聯多個 atempo，
否則 ffmpeg 會報錯「filter atempo has an unreasonable rate」。
"""

from __future__ import annotations

import pytest

from engine.ffmpeg_engine import FFmpegEngine


@pytest.mark.parametrize(
    "speed,expected",
    [
        (0.25, "atempo=0.5,atempo=0.5"),
        (0.5, "atempo=0.5"),
        (0.75, "atempo=0.75"),
        (1.0, "atempo=1"),
        (1.25, "atempo=1.25"),
        (2.0, "atempo=2"),
        (2.5, "atempo=2.0,atempo=1.25"),
        (4.0, "atempo=2.0,atempo=2"),
        (8.0, "atempo=2.0,atempo=2.0,atempo=2"),
        (0.125, "atempo=0.5,atempo=0.5,atempo=0.5"),
    ],
)
def test_atempo_chain(speed, expected):
    assert FFmpegEngine._atempo_chain(speed) == expected


def test_atempo_chain_zero_raises():
    with pytest.raises(ValueError, match="speed must be > 0"):
        FFmpegEngine._atempo_chain(0)

    with pytest.raises(ValueError, match="speed must be > 0"):
        FFmpegEngine._atempo_chain(-1.0)


def test_is_video_format():
    assert FFmpegEngine.is_video_format("mp4") is True
    assert FFmpegEngine.is_video_format("mp4_h265") is True
    assert FFmpegEngine.is_video_format("webm") is True
    assert FFmpegEngine.is_video_format("gif") is True
    assert FFmpegEngine.is_video_format("mp3") is False
    assert FFmpegEngine.is_video_format("wav") is False


def test_is_audio_format():
    assert FFmpegEngine.is_audio_format("mp3") is True
    assert FFmpegEngine.is_audio_format("wav") is True
    assert FFmpegEngine.is_audio_format("m4a") is True
    assert FFmpegEngine.is_audio_format("flac") is True
    assert FFmpegEngine.is_audio_format("ogg") is True
    assert FFmpegEngine.is_audio_format("mp4") is False


def test_is_video_source():
    assert FFmpegEngine.is_video_source("movie.mp4") is True
    assert FFmpegEngine.is_video_source("clip.MKV") is True
    assert FFmpegEngine.is_video_source("film.mov") is True
    assert FFmpegEngine.is_video_source("song.mp3") is False
    assert FFmpegEngine.is_video_source("track.flac") is False
    assert FFmpegEngine.is_video_source("archive.zip") is False
