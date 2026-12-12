"""ui.settings.build_settings / validate_trim 契約測試。

對標競品要求：GUI 與 CLI 必須產出完全相同的 settings schema，key 名不能錯
（特別是 video_strip_audio 與「保留原始」這類語言相關字串）。
"""

from __future__ import annotations

from ui.settings import build_settings, validate_trim
from engine.ffmpeg_engine import FFmpegEngine


def test_build_settings_returns_plain_dict_with_all_keys():
    settings = build_settings(
        target_formats=["mp3", "mp4"],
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

    expected_keys = {
        "recursive",
        "target_formats",
        "sample_rate",
        "channels",
        "bitrate",
        "norm",
        "denoise",
        "volume",
        "speed",
        "trim",
        "trim_start",
        "trim_end",
        "meta_title",
        "meta_artist",
        "meta_album",
        "video_resolution",
        "video_bitrate",
        "video_strip_audio",
        "zip_after",
        "delete_after",
        "output_folder",
    }
    assert set(settings) == expected_keys


def test_build_settings_video_strip_audio_key():
    # The engine reads settings["video_strip_audio"], not "strip_audio".
    s_true = build_settings(
        target_formats=["mp4"],
        sample_rate="保留原始", channels="保留原始", bitrate="192k",
        norm=False, denoise=False, volume=1.0, speed=1.0,
        trim=False, trim_start="", trim_end="",
        meta_title="", meta_artist="", meta_album="",
        video_resolution="保留原始", video_bitrate="保留原始",
        video_strip_audio=True,
        recursive=False, zip_after=False, delete_after=False, output_folder="",
    )
    s_false = build_settings(
        target_formats=["mp4"],
        sample_rate="保留原始", channels="保留原始", bitrate="192k",
        norm=False, denoise=False, volume=1.0, speed=1.0,
        trim=False, trim_start="", trim_end="",
        meta_title="", meta_artist="", meta_album="",
        video_resolution="保留原始", video_bitrate="保留原始",
        video_strip_audio=False,
        recursive=False, zip_after=False, delete_after=False, output_folder="",
    )
    assert s_true["video_strip_audio"] is True
    assert s_false["video_strip_audio"] is False
    assert "strip_audio" not in s_true  # wrong key must not exist


def test_build_settings_uses_placeholder_not_translated():
    s = build_settings(
        target_formats=["mp3"],
        sample_rate="保留原始",
        channels="保留原始",
        bitrate="192k",
        norm=False, denoise=False, volume=1.0, speed=1.0,
        trim=False, trim_start="", trim_end="",
        meta_title="", meta_artist="", meta_album="",
        video_resolution="保留原始",
        video_bitrate="保留原始",
        video_strip_audio=False,
        recursive=False, zip_after=False, delete_after=False, output_folder="",
    )
    # The engine expects the literal placeholder, not a translated variant.
    assert s["sample_rate"] == "保留原始"
    assert s["video_resolution"] == "保留原始"
    assert s["sample_rate"] not in ("原畫", "自動", "Auto")
    assert s["video_resolution"] not in ("原畫", "自動", "Auto")


def test_build_settings_boolean_coercion():
    s = build_settings(
        target_formats=["mp3"],
        sample_rate="保留原始", channels="保留原始", bitrate="192k",
        norm=1, denoise=0, volume=1, speed=1,
        trim="true", trim_start="", trim_end="",
        meta_title="", meta_artist="", meta_album="",
        video_resolution="保留原始", video_bitrate="保留原始",
        video_strip_audio=0,
        recursive=True, zip_after=False, delete_after=True, output_folder="",
    )
    assert s["norm"] is True
    assert s["denoise"] is False
    assert s["trim"] is True
    assert s["video_strip_audio"] is False
    assert s["recursive"] is True
    assert s["zip_after"] is False
    assert s["delete_after"] is True


def test_build_settings_float_coercion():
    s = build_settings(
        target_formats=["mp3"],
        sample_rate="保留原始", channels="保留原始", bitrate="192k",
        norm=False, denoise=False, volume=1.5, speed=2.0,
        trim=False, trim_start="", trim_end="",
        meta_title="", meta_artist="", meta_album="",
        video_resolution="保留原始", video_bitrate="保留原始",
        video_strip_audio=False,
        recursive=False, zip_after=False, delete_after=False, output_folder="",
    )
    assert isinstance(s["volume"], float)
    assert s["volume"] == 1.5
    assert isinstance(s["speed"], float)
    assert s["speed"] == 2.0


def test_build_settings_trims_whitespace():
    s = build_settings(
        target_formats=["mp3"],
        sample_rate="保留原始", channels="保留原始", bitrate="192k",
        norm=False, denoise=False, volume=1.0, speed=1.0,
        trim=True, trim_start="  00:05  ", trim_end="  00:30  ",
        meta_title="  Title  ", meta_artist="  Artist  ", meta_album="  Album  ",
        video_resolution="保留原始", video_bitrate="保留原始",
        video_strip_audio=False,
        recursive=False, zip_after=False, delete_after=False, output_folder="  /out  ",
    )
    assert s["trim_start"] == "00:05"
    assert s["trim_end"] == "00:30"
    assert s["meta_title"] == "Title"
    assert s["meta_artist"] == "Artist"
    assert s["meta_album"] == "Album"
    # output_folder is passed through as-is (build_settings does not strip it);
    # callers that need trimming do it before invoking build_settings.
    assert s["output_folder"] == "  /out  "


def test_build_settings_target_formats_copied_list():
    formats = ["mp3", "mp4"]
    s = build_settings(
        target_formats=formats,
        sample_rate="保留原始", channels="保留原始", bitrate="192k",
        norm=False, denoise=False, volume=1.0, speed=1.0,
        trim=False, trim_start="", trim_end="",
        meta_title="", meta_artist="", meta_album="",
        video_resolution="保留原始", video_bitrate="保留原始",
        video_strip_audio=False,
        recursive=False, zip_after=False, delete_after=False, output_folder="",
    )
    assert s["target_formats"] == ["mp3", "mp4"]
    # Mutating the returned list must not mutate the caller's list.
    s["target_formats"].append("wav")
    assert formats == ["mp3", "mp4"]
