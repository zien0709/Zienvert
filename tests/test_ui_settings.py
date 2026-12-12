"""Headless tests for the GUI -> engine settings contract."""
from __future__ import annotations

from ui.settings import build_settings, validate_trim


def _settings(**overrides):
    base = dict(
        target_formats=["mp3"],
        sample_rate="保留原始",
        channels="保留原始",
        bitrate="192k",
        norm=False,
        denoise=False,
        volume=1.0,
        speed=1.0,
        trim=False,
        trim_start="",
        trim_end="",
        meta_title="",
        meta_artist="",
        meta_album="",
        video_resolution="保留原始",
        video_bitrate="保留原始",
        video_strip_audio=False,
        recursive=False,
        zip_after=False,
        delete_after=False,
        output_folder="",
    )
    base.update(overrides)
    return base


def test_settings_use_engine_key_names():
    settings = build_settings(**_settings(video_strip_audio=True))
    assert settings["video_strip_audio"] is True
    assert "strip_audio" not in settings
    assert settings["video_resolution"] == "保留原始"
    assert settings["video_bitrate"] == "保留原始"


def test_settings_trim_values_are_stripped():
    settings = build_settings(**_settings(trim=True, trim_start=" 00:05 ", trim_end=" 00:30 "))
    assert settings["trim_start"] == "00:05"
    assert settings["trim_end"] == "00:30"


def test_validate_trim_accepts_seconds_and_clock():
    parse = lambda value: 15.0 if value == "15" else 90.0
    assert validate_trim(True, "15", "01:30", parse) is None


def test_validate_trim_rejects_backwards_range():
    parse = lambda value: {"10": 10.0, "5": 5.0}.get(value, -1.0)
    message = validate_trim(True, "10", "5", parse)
    assert message is not None
    assert "起始" in message


def test_validate_trim_rejects_bad_format():
    parse = lambda value: -1.0
    message = validate_trim(True, "abc", "", parse)
    assert message is not None
    assert "格式" in message


def test_validate_trim_ignored_when_disabled():
    parse = lambda value: -1.0
    assert validate_trim(False, "abc", "def", parse) is None
