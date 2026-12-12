"""Pure helpers that turn GUI widget values into the engine's settings dict.

Keeping this out of ``ui/app.py`` means the contract can be tested without a
display server. ``FFmpegEngine.run()`` only accepts plain dicts, so the GUI and
the CLI must produce exactly the same keys.
"""
from __future__ import annotations

from typing import Callable


def validate_trim(
    enabled: bool,
    start_raw: str,
    end_raw: str,
    parse_time: Callable[[str], float],
) -> str | None:
    """Return an error message, or ``None`` when the trim range is usable."""
    if not enabled:
        return None
    start = parse_time(start_raw) if start_raw else -1.0
    end = parse_time(end_raw) if end_raw else -1.0
    if start_raw and start < 0:
        return "起始時間格式不符。請輸入秒數 (15) 或 MM:SS (01:20) 或 HH:MM:SS (00:01:20)。"
    if end_raw and end < 0:
        return "結束時間格式不符。請輸入秒數 (15) 或 MM:SS (01:20) 或 HH:MM:SS (00:01:20)。"
    if start_raw and end_raw and start >= end:
        return "起始時間必須小於結束時間。"
    return None


def build_settings(
    *,
    target_formats: list[str],
    sample_rate: str,
    channels: str,
    bitrate: str,
    norm: bool,
    denoise: bool,
    volume: float,
    speed: float,
    trim: bool,
    trim_start: str,
    trim_end: str,
    meta_title: str,
    meta_artist: str,
    meta_album: str,
    video_resolution: str,
    video_bitrate: str,
    video_strip_audio: bool,
    recursive: bool,
    zip_after: bool,
    delete_after: bool,
    output_folder: str,
) -> dict:
    """Build the exact settings schema consumed by ``FFmpegEngine.run``.

    The key names matter: ``video_strip_audio`` (not ``strip_audio``) and
    ``保留原始`` (not ``原畫`` / ``自動``) are what the engine expects.
    """
    return {
        "recursive": recursive,
        "target_formats": list(target_formats),
        "sample_rate": sample_rate,
        "channels": channels,
        "bitrate": bitrate,
        "norm": bool(norm),
        "denoise": bool(denoise),
        "volume": float(volume),
        "speed": float(speed),
        "trim": bool(trim),
        "trim_start": trim_start.strip(),
        "trim_end": trim_end.strip(),
        "meta_title": meta_title.strip(),
        "meta_artist": meta_artist.strip(),
        "meta_album": meta_album.strip(),
        "video_resolution": video_resolution,
        "video_bitrate": video_bitrate,
        "video_strip_audio": bool(video_strip_audio),
        "zip_after": bool(zip_after),
        "delete_after": bool(delete_after),
        "output_folder": output_folder,
    }
