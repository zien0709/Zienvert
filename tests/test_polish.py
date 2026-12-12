"""打磨基礎功能的回歸測試。

每一個測試都對應一個真實修掉的 bug，或一條新保證。
這些測試都是 zinc 級 rigor 的要求：一個「cannot」對應一個失敗測試，
保證 list 不會悄悄過時。
"""
from __future__ import annotations

import io
import os
import subprocess
import sys
import json
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from engine.ffmpeg_engine import FFmpegEngine
from task_queue.queue_manager import QueueManager
from cli import parse_and_run


# ---------- helper: 假的 ffmpeg，會真的在 cmd[-1] 建立輸出檔 ----------
class _FakeProc:
    """假的 subprocess.Popen：依 command 最後一個參數寫一個假輸出，returncode 可控。"""

    def __init__(self, cmd, rc=0, **_kw):
        self.cmd = cmd
        self.returncode = rc
        out = cmd[-1]
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        with open(out, "wb") as f:
            f.write(b"fake-output")
        # 給一條基本的 stderr 進度流，避免進度解析路徑漏測
        self.stderr = io.StringIO("Duration: 00:01:00.00\ntime=00:00:30.00 speed=1.0x\n")

    def wait(self):
        return self.returncode


def _run(engine, src, settings, log=None):
    logs = [] if log is None else log
    return engine.run(
        [{"src": str(src), "name": os.path.basename(str(src))}],
        settings,
        progress_callback=lambda *a: None,
        log_callback=lambda m: logs.append(m),
        check_cancel=lambda: False,
    )


# ─────────────────────────── Zip Slip ───────────────────────────────────
def test_zip_slip_sibling_prefix_blocked(tmp_path):
    """前綴字串相同但實際在 temp_dir 之外的成員，必須被 commonpath 擋下。

    舊的 `target_path.startswith(temp_dir)` 會把
    ``foo_extracted_temp_abc123_evil/pwn.mp3``（在 temp 同層的 sibling）
    當合法，因為它的字串前綴跟 ``foo_extracted_temp_abc123`` 重疊。
    這正是 CVE 級別的漏洞，用 os.path.commonpath 修復。
    """
    engine = FFmpegEngine()
    fixed = MagicMock(); fixed.hex = "deadbeefcafe1234"
    src = tmp_path / "evil.zip"
    temp_name = src.name + "_extracted_temp_deadbeef"
    sibling = temp_name + "_evil"
    with zipfile.ZipFile(src, "w") as zf:
        zf.writestr(f"../{sibling}/pwn.mp3", "bad")
    logs = []
    with patch("engine.ffmpeg_engine.uuid.uuid4", return_value=fixed):
        _run(engine, src, {"target_formats": ["mp3"], "output_folder": str(tmp_path)}, logs)
    assert any("Zip Slip" in m for m in logs)
    assert not (tmp_path / sibling).exists()


def test_normal_zip_extracts_and_converts(tmp_path):
    """合法的 ZIP 仍然要能解壓並轉檔成功。"""
    engine = FFmpegEngine()
    inner = tmp_path / "song.mp3"; inner.write_bytes(b"ID3" + b"\xff\xfb" * 50)
    src = tmp_path / "good.zip"
    with zipfile.ZipFile(src, "w") as zf:
        zf.write(inner, "song.mp3")
    out = tmp_path / "out"; out.mkdir()
    with patch("engine.ffmpeg_engine.subprocess.Popen", side_effect=lambda cmd, **kw: _FakeProc(cmd, 0)):
        stats = _run(engine, src, {"target_formats": ["mp3"], "output_folder": str(out)})
    assert stats["ok"] >= 1


# ───────────────────────── delete_after only on success ─────────────────
def test_delete_after_keeps_source_on_failure(tmp_path):
    """轉檔失敗絕不刪除原始檔 — 這是資料遺失 bug。"""
    engine = FFmpegEngine()
    src = tmp_path / "a.mp3"; src.write_bytes(b"ID3" + b"\xff\xfb" * 50)
    out = tmp_path / "out"; out.mkdir()
    with patch("engine.ffmpeg_engine.subprocess.Popen", side_effect=lambda cmd, **kw: _FakeProc(cmd, 1)), \
         patch("engine.ffmpeg_engine.send2trash") as s2t:
        stats = _run(engine, src,
                     {"target_formats": ["mp3"], "output_folder": str(out), "delete_after": True})
    s2t.assert_not_called()
    assert src.exists()
    assert stats["failed"] >= 1


def test_delete_after_trashes_on_success(tmp_path):
    """轉檔成功時 delete_after 要把原始檔送進資源回收桶。"""
    engine = FFmpegEngine()
    src = tmp_path / "a.mp3"; src.write_bytes(b"ID3" + b"\xff\xfb" * 50)
    out = tmp_path / "out"; out.mkdir()
    with patch("engine.ffmpeg_engine.subprocess.Popen", side_effect=lambda cmd, **kw: _FakeProc(cmd, 0)), \
         patch("engine.ffmpeg_engine.send2trash") as s2t:
        _run(engine, src,
             {"target_formats": ["mp3"], "output_folder": str(out), "delete_after": True})
    s2t.assert_called_once()


def test_delete_after_without_send2trash_keeps_source(tmp_path):
    """沒有 send2trash 時寧可保留原始檔，也不做不可逆的永久刪除。"""
    engine = FFmpegEngine()
    src = tmp_path / "a.mp3"; src.write_bytes(b"ID3" + b"\xff\xfb" * 50)
    out = tmp_path / "out"; out.mkdir()
    logs = []
    with patch("engine.ffmpeg_engine.subprocess.Popen", side_effect=lambda cmd, **kw: _FakeProc(cmd, 0)), \
         patch("engine.ffmpeg_engine.send2trash", None):
        stats = _run(engine, src,
                     {"target_formats": ["mp3"], "output_folder": str(out), "delete_after": True}, logs)
    assert stats["ok"] >= 1
    assert src.exists(), "source must survive when the recycle bin is unavailable"
    assert any("保留原始檔" in m for m in logs)


# ─────────────────────────── atempo chaining ────────────────────────────
def test_atempo_chain_below_half():
    """speed < 0.5 時要串接多個 atempo=0.5。"""
    assert FFmpegEngine._atempo_chain(0.25) == "atempo=0.5,atempo=0.5"


def test_atempo_chain_above_two():
    """speed > 2.0 時要串接多個 atempo=2.0。"""
    assert FFmpegEngine._atempo_chain(4.0) == "atempo=2.0,atempo=2"


def test_atempo_chain_normal():
    """正常範圍內的 speed 只產生一個 atempo。"""
    assert FFmpegEngine._atempo_chain(1.2) == "atempo=1.2"


def test_atempo_chain_zero_raises():
    with pytest.raises(ValueError):
        FFmpegEngine._atempo_chain(0)


def test_speed_command_chained(tmp_path):
    """_audio_args 真的把 _atempo_chain 結果放進 filter chain。"""
    args = FFmpegEngine()._audio_args("mp3", {"speed": 0.25, "bitrate": "192k"})
    assert "atempo=0.5,atempo=0.5" in args[args.index("-filter:a") + 1]


# ──────────────────── odd dimensions + libx264 ─────────────────────────
def test_even_floor_scale_default_mp4():
    """未指定解析度時 MP4 預設要加偶數化 scale，不然 libx264 遇到奇數源會崩。"""
    args = FFmpegEngine()._video_args("mp4", {})
    assert "scale=trunc(iw/2)*2:trunc(ih/2)*2" in args


def test_even_floor_not_applied_with_resolution():
    """使用者明確指定解析度時，用他自己的 scale=-2:N，不要再疊一個 floor。"""
    args = FFmpegEngine()._video_args("mp4", {"video_resolution": "720p"})
    assert "scale=-2:720" in args
    assert "trunc(iw/2)" not in " ".join(args)


@pytest.mark.integration
def test_odd_dimensions_real_ffmpeg(tmp_path):
    """真的起 FFmpeg：321x241 的 testsrc 轉 MP4，要成功。"""
    exe = FFmpegEngine.get_exe()
    src = tmp_path / "odd.mp4"
    r = subprocess.run(
        [exe, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
         "-i", "testsrc=size=321x241:rate=10:duration=1", "-vcodec", "libx264",
         "-pix_fmt", "yuv444p", str(src)],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        pytest.skip("cannot generate odd test source")
    out = tmp_path / "out"; out.mkdir()
    engine = FFmpegEngine()
    stats = _run(engine, src, {"target_formats": ["mp4"], "output_folder": str(out)})
    assert stats["ok"] == 1, "odd-dimension source must convert via even-floor scale"
    assert (out / "odd.mp4").exists()


# ─────────────────── FLAC/WAV 不送 -b:a ─────────────────────────────────
def test_flac_no_bitrate():
    args = FFmpegEngine()._audio_args("flac", {"bitrate": "320k"})
    assert "-b:a" not in args


def test_wav_no_bitrate():
    args = FFmpegEngine()._audio_args("wav", {"bitrate": "320k"})
    assert "-b:a" not in args


# ───────────────── zip_after 檔名碰撞加序號 ─────────────────────────────
def test_zip_after_uniquify(tmp_path):
    """已有的「工作站批次產出包裹.zip」不能被默默覆蓋，要自動加 _1。"""
    engine = FFmpegEngine()
    src = tmp_path / "a.mp3"; src.write_bytes(b"ID3" + b"\xff\xfb" * 50)
    out = tmp_path / "out"; out.mkdir()
    existing = out / "工作站批次產出包裹.zip"; existing.write_bytes(b"old-zip")
    with patch("engine.ffmpeg_engine.subprocess.Popen", side_effect=lambda cmd, **kw: _FakeProc(cmd, 0)):
        _run(engine, src,
             {"target_formats": ["mp3"], "output_folder": str(out), "zip_after": True})
    assert existing.read_bytes() == b"old-zip"
    assert (out / "工作站批次產出包裹_1.zip").exists()


# ───────────── 佇列去重用正規化路徑 ────────────────────────────────────
def test_queue_dedup_normalized(tmp_path):
    """同一個檔案的兩種寫法（含 .. 的相對路徑 vs 絕對路徑）只算一次。"""
    qm = QueueManager()
    a = tmp_path / "a.mp3"; a.write_bytes(b"ID3")
    sub = tmp_path / "sub"; sub.mkdir()
    assert qm.add(str(a)) is True
    assert qm.add(str(sub / ".." / "a.mp3")) is False
    assert len(qm.files) == 1


def test_queue_clear_resets_keys(tmp_path):
    """clear() 必須同時清掉 key set，不然清空後無法再加回同一個檔案。"""
    qm = QueueManager()
    a = tmp_path / "a.mp3"; a.write_bytes(b"ID3")
    qm.add(str(a))
    qm.clear()
    assert qm.add(str(a)) is True


# ───────────── config 原子寫入 + 型別過濾 ──────────────────────────────
def test_config_atomic_save_crash_safe(tmp_path):
    """json.dump 失敗時，原本的 config 檔不能被覆蓋或清空。"""
    import config
    with patch("config._home_config", side_effect=lambda name: tmp_path / name):
        mgr = config.ConfigManager()
        mgr.update("theme", "Light")
        original = (tmp_path / ".zienvert_config.json").read_text(encoding="utf-8")
        with patch("config.json.dump", side_effect=OSError("disk full")):
            mgr.save_config()
        assert (tmp_path / ".zienvert_config.json").read_text(encoding="utf-8") == original


def test_config_typed_merge_rejects_junk(tmp_path):
    """load_config 必須拒絕型別錯誤的 key，不能讓手編輯壞檔污染 state。"""
    import config
    (tmp_path / ".zienvert_config.json").write_text(
        json.dumps({"theme": 123, "recursive": "yes", "output_folder": "/x", "junk": {"a": 1}}),
        encoding="utf-8",
    )
    with patch("config._home_config", side_effect=lambda name: tmp_path / name):
        mgr = config.ConfigManager()
    assert mgr.settings["theme"] == "Dark"
    assert mgr.settings["recursive"] is False
    assert mgr.settings["output_folder"] == "/x"
    assert "junk" not in mgr.settings


def test_config_isolation_new_name(tmp_path):
    """conftest 的 _isolate_config 必須攔截新的 zienvert_config.json。"""
    from config import ConfigManager
    mgr = ConfigManager()
    assert str(tmp_path) in str(mgr.config_file)


# ───────────── CLI 退出碼與驗證 ─────────────────────────────────────────
def test_cli_exit_code_success(sample_audio_file):
    with patch("cli.FFmpegEngine") as me:
        me.return_value.run.return_value = {"ok": 1, "failed": 0, "cancelled": False}
        assert parse_and_run([str(sample_audio_file)]) == 0


def test_cli_exit_code_failure(sample_audio_file):
    with patch("cli.FFmpegEngine") as me:
        me.return_value.run.return_value = {"ok": 0, "failed": 2, "cancelled": False}
        assert parse_and_run([str(sample_audio_file)]) == 1


def test_cli_exit_code_no_files(tmp_path):
    with patch("cli.FFmpegEngine"):
        assert parse_and_run([str(tmp_path / "nope.mp3")]) == 1


def test_cli_bad_speed_exit2(sample_audio_file):
    """--speed 0 必須 parser.error 出 SystemExit(2)。"""
    with pytest.raises(SystemExit) as ei:
        parse_and_run([str(sample_audio_file), "-s", "0"])
    assert ei.value.code == 2


def test_cli_bad_trim_exit2(sample_audio_file):
    """--end <= --start 必須 parser.error 出 SystemExit(2)。"""
    with pytest.raises(SystemExit) as ei:
        parse_and_run([str(sample_audio_file), "--start", "50", "--end", "10"])
    assert ei.value.code == 2


# ───────────── engine.run 回傳 stats dict ───────────────────────────────
def test_run_returns_stats(tmp_path):
    """run() 要回傳可被 CLI 用的 stats dict。"""
    engine = FFmpegEngine()
    src = tmp_path / "a.mp3"; src.write_bytes(b"ID3")
    out = tmp_path / "out"; out.mkdir()
    with patch("engine.ffmpeg_engine.subprocess.Popen", side_effect=lambda cmd, **kw: _FakeProc(cmd, 0)):
        stats = _run(engine, src, {"target_formats": ["mp3"], "output_folder": str(out)})
    assert isinstance(stats, dict)
    assert stats["ok"] == 1
    assert stats["failed"] == 0
