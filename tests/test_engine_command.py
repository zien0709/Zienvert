"""FFmpeg 命令列建構測試（對標競品：每個編碼選項都要可預測、可測試）。

涵蓋:
- 所有音訊格式 (mp3/wav/m4a/flac/ogg) 的 codec 與位元率
- 所有影片格式 (mp4/libx264, mp4_h265/libx265, webm/vp9, gif) 的 vcodec/preset/CRF
- 奇數解析度自動向下取整到偶數 (x264/x265 需要)
- 解析度預設 (1080p/720p/...) 套用
- 影片位元率會把 -crf 移除
- video_strip_audio 與 gif 無音軌
- 位元率設定後不對 WAV/FLAC 加 -b:a
- metadata 傳遞
- atempo 連鎖 (超出 [0.5, 2.0] 的速度)
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from engine.ffmpeg_engine import FFmpegEngine, VIDEO_CODECS


def _cmd(engine: FFmpegEngine, fmt: str, settings: dict | None = None) -> list[str]:
    ext = VIDEO_CODECS.get(fmt, {}).get("ext", fmt)
    return engine._build_command(
        "/usr/bin/ffmpeg", f"/tmp/in.{ext}", f"/tmp/out.{ext}", fmt, settings or {}
    )


# ------------------------------------------------------------------ audio
@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
@pytest.mark.parametrize(
    "fmt,codec,ext,expect_bitrate",
    [
        ("mp3", "libmp3lame", "mp3", True),
        ("wav", "pcm_s16le", "wav", False),
        ("m4a", "aac", "m4a", True),
        ("flac", "flac", "flac", False),
        ("ogg", "libvorbis", "ogg", True),
    ],
)
def test_audio_codec_and_bitrate(mock_exe, engine, fmt, codec, ext, expect_bitrate):
    cmd = _cmd(engine, fmt, {"bitrate": "320k"})
    assert f"-acodec {codec}" in " ".join(cmd)
    assert cmd[-1].endswith(f".{ext}")
    if expect_bitrate:
        assert "-b:a" in cmd and "320k" in cmd
    else:
        # Lossless: ffmpeg ignores -b:a, so engine must not emit it.
        assert "-b:a" not in cmd


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_audio_filters_volume_denoise_norm(mock_exe, engine):
    cmd = _cmd(
        engine,
        "mp3",
        {
            "volume": 1.5,
            "denoise": True,
            "norm": True,
            "speed": 1.0,
            "sample_rate": "保留原始",
            "channels": "保留原始",
        },
    )
    joined = " ".join(cmd)
    assert "volume=1.5" in joined
    assert "afftdn=nr=12:nt=w" in joined
    assert "loudnorm=I=-16:TP=-1.5:LRA=11" in joined


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_audio_speed_atempo_chain(mock_exe, engine):
    # In-range speed: single atempo.
    cmd = _cmd(engine, "mp3", {"speed": 1.25})
    assert "atempo=1.25" in " ".join(cmd)
    # Below 0.5: chain two 0.5.
    cmd = _cmd(engine, "mp3", {"speed": 0.25})
    assert "atempo=0.5,atempo=0.5" in " ".join(cmd)
    # Above 2.0: 4.0 -> "atempo=2.0,atempo=2" (final remainder uses :g format).
    cmd = _cmd(engine, "mp3", {"speed": 4.0})
    assert "atempo=2.0,atempo=2" in " ".join(cmd)


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_audio_sample_rate_and_channels(mock_exe, engine):
    cmd = _cmd(
        engine,
        "mp3",
        {
            "sample_rate": "44100 Hz",
            "channels": "Mono (單聲道)",
            "volume": 1.0,
            "denoise": False,
            "norm": False,
            "speed": 1.0,
        },
    )
    joined = " ".join(cmd)
    assert "-ar 44100" in joined
    assert "-ac 1" in joined

    cmd = _cmd(
        engine,
        "mp3",
        {
            "sample_rate": "保留原始",
            "channels": "Stereo (雙聲道)",
            "volume": 1.0,
            "denoise": False,
            "norm": False,
            "speed": 1.0,
        },
    )
    joined = " ".join(cmd)
    assert "-ar" not in joined
    assert "-ac 2" in joined


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_audio_metadata(mock_exe, engine):
    cmd = _cmd(
        engine,
        "mp3",
        {
            "meta_title": "My Song",
            "meta_artist": "Artist Name",
            "meta_album": "Album Name",
            "volume": 1.0,
            "denoise": False,
            "norm": False,
            "speed": 1.0,
            "sample_rate": "保留原始",
            "channels": "保留原始",
        },
    )
    joined = " ".join(cmd)
    assert "-metadata title=My Song" in joined
    assert "-metadata artist=Artist Name" in joined
    assert "-metadata album=Album Name" in joined


# ------------------------------------------------------------------ video
@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_h264_preset_crf(mock_exe, engine):
    cmd = _cmd(engine, "mp4", {})
    joined = " ".join(cmd)
    assert "-vcodec libx264" in joined
    assert "-preset medium" in joined
    assert "-crf 23" in joined
    assert "nvenc" not in joined.lower()
    assert "h264_cuvid" not in joined.lower()


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_h265_preset_crf(mock_exe, engine):
    cmd = _cmd(engine, "mp4_h265", {})
    joined = " ".join(cmd)
    assert "-vcodec libx265" in joined
    assert "-preset medium" in joined
    assert "-crf 28" in joined


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_webm_vp9(mock_exe, engine):
    cmd = _cmd(engine, "webm", {})
    joined = " ".join(cmd)
    assert "-vcodec libvpx-vp9" in joined
    assert "-crf 31" in joined
    assert "-b:v 0" in joined


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_gif_no_audio_15fps(mock_exe, engine):
    cmd = _cmd(engine, "gif", {})
    joined = " ".join(cmd)
    assert "-vcodec gif" in joined
    assert "-an" in joined
    assert "-r 15" in joined


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_video_strip_audio_removes_audio(mock_exe, engine):
    cmd = _cmd(engine, "mp4", {"video_strip_audio": True})
    joined = " ".join(cmd)
    assert "-an" in joined


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_video_audio_codec_aac_192k(mock_exe, engine):
    cmd = _cmd(engine, "mp4", {"video_strip_audio": False})
    joined = " ".join(cmd)
    assert "-acodec aac" in joined
    assert "-b:a 192k" in joined


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_video_resolution_preset(mock_exe, engine):
    cmd = _cmd(engine, "mp4", {"video_resolution": "720p"})
    joined = " ".join(cmd)
    assert "scale=-2:720" in joined


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_video_bitrate_replaces_crf(mock_exe, engine):
    cmd = _cmd(engine, "mp4", {"video_bitrate": "4M"})
    joined = " ".join(cmd)
    assert "-crf" not in joined
    assert "-b:v 4M" in joined


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_odd_dimension_floor_x264_and_x265(mock_exe, engine):
    # No resolution chosen -> engine must add even-dimension floor for x264/x265.
    for fmt in ("mp4", "mp4_h265"):
        cmd = _cmd(engine, fmt, {})
        assert "scale=trunc(iw/2)*2:trunc(ih/2)*2" in " ".join(cmd), fmt


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_video_extra_flags(mock_exe, engine):
    cmd = _cmd(engine, "mp4", {})
    joined = " ".join(cmd)
    assert "-pix_fmt yuv420p" in joined
    assert "+faststart" in joined

    cmd = _cmd(engine, "mp4_h265", {})
    joined = " ".join(cmd)
    assert "-tag:v hvc1" in joined


# ------------------------------------------------------------------ trim in command
@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_trim_start_and_end_in_command(mock_exe, engine):
    cmd = _cmd(
        engine,
        "mp3",
        {"trim": True, "trim_start": "00:05", "trim_end": "00:30"},
    )
    joined = " ".join(cmd)
    assert "-ss 00:05" in joined
    assert "-to 00:30" in joined


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_trim_only_start(mock_exe, engine):
    cmd = _cmd(engine, "mp3", {"trim": True, "trim_start": "10", "trim_end": ""})
    joined = " ".join(cmd)
    assert "-ss 10" in joined
    assert "-to" not in joined


# ------------------------------------------------------------------ stats / run
@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_run_returns_stats_dict(mock_exe, engine, tmp_path: Path):
    src = tmp_path / "song.mp3"
    src.write_bytes(b"ID3" + b"\xff\xfb" * 10)
    out = tmp_path / "out"
    out.mkdir()

    with patch("engine.ffmpeg_engine.subprocess.Popen") as popen:
        proc = popen.return_value
        proc.returncode = 0
        proc.stderr.readline.side_effect = ["", ""]
        proc.wait.return_value = 0
        stats = engine.run(
            [{"src": str(src), "name": src.name}],
            {"target_formats": ["mp3"], "output_folder": str(out)},
            progress_callback=lambda *a: None,
            log_callback=lambda m: None,
            check_cancel=lambda: False,
        )

    assert set(stats) >= {"ok", "failed", "skipped", "outputs", "cancelled"}
    assert stats["ok"] == 1
    assert stats["failed"] == 0
    assert len(stats["outputs"]) == 1


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_run_unknown_format_skipped(mock_exe, engine, tmp_path: Path):
    src = tmp_path / "song.mp3"
    src.write_bytes(b"ID3" + b"\xff\xfb" * 10)
    out = tmp_path / "out"
    out.mkdir()

    with patch("engine.ffmpeg_engine.subprocess.Popen") as popen:
        stats = engine.run(
            [{"src": str(src), "name": src.name}],
            {"target_formats": ["not_a_format"], "output_folder": str(out)},
            progress_callback=lambda *a: None,
            log_callback=lambda m: None,
            check_cancel=lambda: False,
        )

    popen.assert_not_called()
    assert stats["failed"] == 0


@patch("engine.ffmpeg_engine.get_ffmpeg_exe", return_value="/usr/bin/ffmpeg")
def test_run_output_collision_uniquified(mock_exe, engine, tmp_path: Path):
    src = tmp_path / "song.mp3"
    src.write_bytes(b"ID3" + b"\xff\xfb" * 10)
    out = tmp_path / "out"
    out.mkdir()
    # Pre-create an output with the same name to force the counter path.
    (out / "song.mp3").write_bytes(b"existing")

    with patch("engine.ffmpeg_engine.subprocess.Popen") as popen:
        proc = popen.return_value
        proc.returncode = 0
        proc.stderr.readline.side_effect = ["", ""]
        proc.wait.return_value = 0
        stats = engine.run(
            [{"src": str(src), "name": src.name}],
            {"target_formats": ["mp3"], "output_folder": str(out)},
            progress_callback=lambda *a: None,
            log_callback=lambda m: None,
            check_cancel=lambda: False,
        )

    assert stats["ok"] == 1
    # The output should be song_1.mp3, not overwriting song.mp3.
    assert (out / "song_1.mp3").exists() or any(
        "song_1" in o for o in stats["outputs"]
    )
