"""Trim 時間驗證與 parse_time 邊界測試（對標競品：每個輸入欄位都要防禦性驗證）。

涵蓋:
- parse_time: 秒數、MM:SS、HH:MM:SS、空字串、無效格式
- validate_trim: 未啟用、起始/結束無效、起始 >= 結束、邊界相等
"""

from __future__ import annotations

from engine.ffmpeg_engine import FFmpegEngine
from ui.settings import validate_trim


def test_parse_time_seconds():
    assert FFmpegEngine.parse_time("15") == 15.0
    assert FFmpegEngine.parse_time("0") == 0.0
    assert FFmpegEngine.parse_time("1.5") == 1.5


def test_parse_time_mm_ss():
    assert FFmpegEngine.parse_time("01:20") == 80.0
    assert FFmpegEngine.parse_time("10:00") == 600.0


def test_parse_time_hh_mm_ss():
    assert FFmpegEngine.parse_time("00:01:20") == 80.0
    assert FFmpegEngine.parse_time("01:00:00") == 3600.0
    assert FFmpegEngine.parse_time("02:30:15") == 9015.0


def test_parse_time_empty_and_invalid():
    assert FFmpegEngine.parse_time("") == 0.0
    assert FFmpegEngine.parse_time(None) == 0.0
    assert FFmpegEngine.parse_time("abc") == -1.0
    assert FFmpegEngine.parse_time("1:2:3:4") == -1.0
    assert FFmpegEngine.parse_time("1:2:x") == -1.0


def test_trim_disabled_returns_none():
    assert validate_trim(False, "", "", FFmpegEngine.parse_time) is None
    assert validate_trim(False, "00:05", "00:30", FFmpegEngine.parse_time) is None


def test_trim_invalid_start():
    err = validate_trim(True, "not-a-time", "", FFmpegEngine.parse_time)
    assert err is not None and "起始" in err


def test_trim_invalid_end():
    err = validate_trim(True, "", "not-a-time", FFmpegEngine.parse_time)
    assert err is not None and "結束" in err


def test_trim_start_ge_end():
    err = validate_trim(True, "00:30", "00:05", FFmpegEngine.parse_time)
    assert err is not None and "起始時間必須小於結束時間" in err


def test_trim_start_equals_end_rejected():
    err = validate_trim(True, "00:10", "00:10", FFmpegEngine.parse_time)
    assert err is not None


def test_trim_valid_range_returns_none():
    assert (
        validate_trim(True, "00:05", "00:30", FFmpegEngine.parse_time) is None
    )
    assert validate_trim(True, "10", "30", FFmpegEngine.parse_time) is None
    assert (
        validate_trim(True, "00:01:00", "00:02:00", FFmpegEngine.parse_time)
        is None
    )


def test_trim_only_start_no_end():
    assert validate_trim(True, "00:05", "", FFmpegEngine.parse_time) is None


def test_trim_only_end_no_start():
    assert validate_trim(True, "", "00:30", FFmpegEngine.parse_time) is None
