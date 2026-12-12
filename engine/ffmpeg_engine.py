"""FFmpeg command-line engine for audio and video conversion.

Supports: MP3, WAV, M4A, FLAC, OGG (audio) and MP4 (H.264), MP4 (H.265),
WebM (VP9+Opus), GIF (video). All settings are stateless and driven by the
``settings`` dict passed to ``run()``.

Polish round (2026-12-12):
- Zip Slip uses os.path.commonpath (not startswith) — catches sibling-prefix attacks
- delete_after only deletes when at least one output for that file succeeded
- atempo chains for speeds outside [0.5, 2.0]
- libx264/libx265 auto-floor to even dimensions when no resolution is set
- WAV/FLAC don't get a meaningless -b:a
- zip_after uniquifies on collision (no silent overwrite)
- run() returns a stats dict so callers can exit with correct code
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import uuid
import zipfile
from typing import Callable, Optional

from imageio_ffmpeg import get_ffmpeg_exe

try:
    from send2trash import send2trash
except ImportError:
    send2trash = None

SUPPORTED_EXTENSIONS = (
    ".webm", ".mp4", ".mkv", ".avi", ".mov", ".flv", ".wmv", ".m4v",
    ".m4a", ".wav", ".flac", ".ogg", ".aac", ".wma", ".mp3", ".opus", ".ts",
)

# Extensions that carry a video stream. Audio-only sources cannot be encoded
# with a video codec, so video targets are skipped for them instead of letting
# ffmpeg fail with "Output file does not contain any stream".
VIDEO_SOURCE_EXTENSIONS = (
    ".webm", ".mp4", ".mkv", ".avi", ".mov", ".flv", ".wmv", ".m4v", ".ts", ".gif",
)

AUDIO_CODECS = {
    "mp3": ("libmp3lame", "mp3"),
    "wav": ("pcm_s16le", "wav"),
    "m4a": ("aac", "m4a"),
    "flac": ("flac", "flac"),
    "ogg": ("libvorbis", "ogg"),
}

VIDEO_CODECS = {
    "mp4": {"vcodec": "libx264", "acodec": "aac", "ext": "mp4",
            "extra": ["-pix_fmt", "yuv420p", "-movflags", "+faststart"]},
    "mp4_h265": {"vcodec": "libx265", "acodec": "aac", "ext": "mp4",
                 "extra": ["-pix_fmt", "yuv420p", "-movflags", "+faststart", "-tag:v", "hvc1"]},
    "webm": {"vcodec": "libvpx-vp9", "acodec": "libopus", "ext": "webm", "extra": []},
    "gif": {"vcodec": "gif", "acodec": None, "ext": "gif", "extra": []},
}

RESOLUTION_MAP = {
    "4320p (8K)": "scale=-2:4320", "2160p (4K)": "scale=-2:2160",
    "1440p (2K)": "scale=-2:1440", "1080p": "scale=-2:1080",
    "720p": "scale=-2:720", "480p": "scale=-2:480", "360p": "scale=-2:360",
}


class FFmpegEngine:
    def __init__(self) -> None:
        self.current_process: Optional[subprocess.Popen] = None

    @staticmethod
    def get_exe() -> str:
        return get_ffmpeg_exe()

    @staticmethod
    def parse_time(t_str: str) -> float:
        if not t_str:
            return 0.0
        parts = str(t_str).split(":")
        try:
            if len(parts) == 3:
                return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
            elif len(parts) == 2:
                return float(parts[0]) * 60 + float(parts[1])
            elif len(parts) == 1:
                return float(parts[0])
        except ValueError:
            return -1.0
        return -1.0

    @staticmethod
    def _atempo_chain(speed: float) -> str:
        """FFmpeg's atempo only accepts [0.5, 2.0] per instance.

        Chain multiple atempo filters for out-of-range speeds:
          0.25 -> "atempo=0.5,atempo=0.5"
          4.0  -> "atempo=2.0,atempo=2.0"
          1.2  -> "atempo=1.2"
        """
        if speed <= 0:
            raise ValueError("speed must be > 0")
        parts: list[str] = []
        remaining = float(speed)
        while remaining > 2.0:
            parts.append("atempo=2.0")
            remaining /= 2.0
        while remaining < 0.5:
            parts.append("atempo=0.5")
            remaining /= 0.5
        parts.append(f"atempo={remaining:g}")
        return ",".join(parts)

    @staticmethod
    def is_video_format(fmt: str) -> bool:
        return fmt in VIDEO_CODECS

    @staticmethod
    def is_audio_format(fmt: str) -> bool:
        return fmt in AUDIO_CODECS

    @staticmethod
    def is_video_source(path: str) -> bool:
        return path.lower().endswith(VIDEO_SOURCE_EXTENSIONS)

    def run(self, queue_files, settings, progress_callback, log_callback, check_cancel):
        """Stateless batch engine. Returns a stats dict:
            {"ok": int, "failed": int, "outputs": list[str], "cancelled": bool}
        """
        target_formats = settings.get("target_formats", ["mp3"])
        total_files = len(queue_files)
        converted_output_files: list[str] = []
        stats = {
            "ok": 0,
            "failed": 0,
            "skipped": 0,
            "outputs": converted_output_files,
            "cancelled": False,
        }
        ffmpeg_exe = self.get_exe()
        self.current_process = None

        trim_start_sec = self.parse_time(settings.get("trim_start", ""))
        trim_end_sec = self.parse_time(settings.get("trim_end", ""))

        log_callback(f"🚀 === 啟動自動化工作流，佇列共 {total_files} 個任務 ===\n")

        for f_idx, file_item in enumerate(queue_files):
            if check_cancel():
                stats["cancelled"] = True
                break
            src, name = file_item["src"], file_item["name"]
            temp_dir, files_to_process, is_zip_task = None, [], src.lower().endswith(".zip")
            file_had_success = False

            if is_zip_task:
                log_callback(f"⏳ 正在解壓：{name}...\n")
                temp_dir = src + f"_extracted_temp_{uuid.uuid4().hex[:8]}"
                os.makedirs(temp_dir, exist_ok=True)
                temp_root = os.path.abspath(temp_dir)
                try:
                    with zipfile.ZipFile(src, "r") as z_ref:
                        for member in z_ref.namelist():
                            if not os.path.basename(member):
                                continue
                            target_path = os.path.abspath(os.path.join(temp_dir, member))
                            # commonpath catches sibling-prefix attacks that
                            # startswith(temp_dir) would miss, e.g.
                            # "foo_extracted_temp_abc_evil/pwn.mp3" vs
                            # "foo_extracted_temp_abc/...".
                            try:
                                safe = os.path.commonpath([temp_root, target_path]) == temp_root
                            except ValueError:
                                safe = False  # different drives on Windows
                            if not safe:
                                raise Exception(f"Zip Slip 攻擊: {member}")
                        z_ref.extractall(temp_dir)
                    for r_d, _, fs in os.walk(temp_dir):
                        for f in fs:
                            if f.lower().endswith(SUPPORTED_EXTENSIONS):
                                files_to_process.append(os.path.join(r_d, f))
                except Exception as ex:
                    log_callback(f"❌ 壓縮檔處置出錯: {ex}\n")
                    shutil.rmtree(temp_dir, ignore_errors=True)
                    temp_dir = None
                    continue
            else:
                files_to_process.append(src)

            if is_zip_task:
                final_out_dir = os.path.join(
                    settings.get("output_folder", "") or os.path.dirname(src),
                    f"{os.path.splitext(name)[0]}_轉檔產出",
                )
                os.makedirs(final_out_dir, exist_ok=True)
            else:
                final_out_dir = settings.get("output_folder", "") or os.path.dirname(src)
            if final_out_dir:
                os.makedirs(final_out_dir, exist_ok=True)

            for current_file in files_to_process:
                if check_cancel():
                    stats["cancelled"] = True
                    break
                base_name = os.path.splitext(os.path.basename(current_file))[0]

                for fmt in target_formats:
                    if check_cancel():
                        stats["cancelled"] = True
                        break

                    fmt_info = VIDEO_CODECS.get(fmt)
                    if not fmt_info:
                        if fmt in AUDIO_CODECS:
                            fmt_info = {"ext": fmt}
                        else:
                            log_callback(f"⚠️ 未知格式 {fmt}，跳過\n")
                            continue
                    elif not self.is_video_source(current_file):
                        log_callback(
                            f"⚠️ 略過 {fmt}：{os.path.basename(current_file)} 沒有影像來源\n"
                        )
                        stats["skipped"] += 1
                        continue

                    ext = fmt_info["ext"]
                    out_name = f"{base_name}.{ext}"
                    final_out_path = os.path.join(final_out_dir, out_name)

                    if os.path.abspath(current_file).lower() == os.path.abspath(final_out_path).lower():
                        out_name = f"{base_name}_converted.{ext}"
                        final_out_path = os.path.join(final_out_dir, out_name)

                    counter = 1
                    base_out_name = os.path.splitext(out_name)[0]
                    while os.path.exists(final_out_path) or final_out_path in converted_output_files:
                        out_name = f"{base_out_name}_{counter}.{ext}"
                        final_out_path = os.path.join(final_out_dir, out_name)
                        counter += 1

                    try:
                        cmd = self._build_command(ffmpeg_exe, current_file, final_out_path, fmt, settings)
                    except ValueError as ve:
                        log_callback(f"❌ 參數錯誤: {ve}\n")
                        stats["failed"] += 1
                        continue
                    log_callback(f"⏳ 轉檔: {os.path.basename(current_file)} -> {out_name}...\n")

                    try:
                        self.current_process = subprocess.Popen(
                            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                            universal_newlines=True, encoding="utf-8", errors="ignore",
                        )
                        duration_seconds = 0.0
                        while True:
                            line = self.current_process.stderr.readline()
                            if not line:
                                break
                            if "Duration:" in line:
                                duration_match = re.search(
                                    r"Duration:\s*(\d+):(\d+):(\d+)\.(\d+)", line
                                )
                                if duration_match:
                                    duration_seconds = (
                                        int(duration_match.group(1)) * 3600
                                        + int(duration_match.group(2)) * 60
                                        + int(duration_match.group(3))
                                        + int(duration_match.group(4)) / 100.0
                                    )
                                    if settings.get("trim"):
                                        if trim_end_sec > 0:
                                            duration_seconds = trim_end_sec - trim_start_sec
                                        else:
                                            duration_seconds = duration_seconds - trim_start_sec
                                        if duration_seconds <= 0:
                                            duration_seconds = 1.0

                            if "time=" in line and duration_seconds > 0:
                                time_match = re.search(r"time=(\d+):(\d+):(\d+)\.(\d+)", line)
                                speed_match = re.search(r"speed=\s*([\d\.]+)x", line)
                                if time_match:
                                    curr_seconds = (
                                        int(time_match.group(1)) * 3600
                                        + int(time_match.group(2)) * 60
                                        + int(time_match.group(3))
                                        + int(time_match.group(4)) / 100.0
                                    )
                                    file_progress = min(1.0, curr_seconds / duration_seconds)
                                    overall_idx = (f_idx / total_files) + (file_progress / total_files)
                                    spd = speed_match.group(1) + "x" if speed_match else "N/A"
                                    lbl_text = f"進度: {os.path.basename(current_file)} ({int(file_progress * 100)}%) | 速度: {spd}"
                                    progress_callback(overall_idx, lbl_text)

                        self.current_process.wait()
                        if self.current_process.returncode == 0:
                            log_callback(f"✅ 成功：{out_name}\n")
                            converted_output_files.append(final_out_path)
                            stats["ok"] += 1
                            file_had_success = True
                        else:
                            if os.path.exists(final_out_path):
                                try:
                                    os.remove(final_out_path)
                                except OSError:
                                    pass
                            if check_cancel():
                                stats["cancelled"] = True
                            else:
                                log_callback(f"❌ 轉檔崩潰，代碼 {self.current_process.returncode}\n")
                                stats["failed"] += 1
                    except Exception as err:
                        log_callback(f"❌ 異常: {err}\n")
                        stats["failed"] += 1
                    finally:
                        if self.current_process:
                            self.current_process.stderr.close()
                            self.current_process = None

            if temp_dir and os.path.exists(temp_dir):
                shutil.rmtree(temp_dir, ignore_errors=True)

            # delete_after only fires when at least one output succeeded for this
            # source. A failed conversion must never delete the source — that's
            # data loss.
            if settings.get("delete_after") and not is_zip_task and not check_cancel() and file_had_success:
                try:
                    if send2trash:
                        send2trash(src)
                        log_callback(f"🗑️ 已安全將原始檔移至資源回收桶: {name}\n")
                    else:
                        # Settled rule: delete means recycle bin. If send2trash is
                        # unavailable we keep the source instead of falling back to
                        # os.remove(), which would be irreversible data loss.
                        log_callback(f"⚠️ 未安裝 send2trash，已保留原始檔（不做永久刪除）: {name}\n")
                except Exception as e:
                    log_callback(f"⚠️ 刪除原始檔失敗: {e}\n")
            elif settings.get("delete_after") and not is_zip_task and not file_had_success:
                log_callback(f"⚠️ 轉檔未成功，保留原始檔: {name}\n")

        if settings.get("zip_after") and converted_output_files and not check_cancel():
            log_callback("⏳ 正在封裝為壓縮包...\n")
            zip_out_dir = settings.get("output_folder") or os.path.dirname(queue_files[0]["src"])
            if zip_out_dir:
                os.makedirs(zip_out_dir, exist_ok=True)
            final_zip_path = os.path.join(zip_out_dir, "工作站批次產出包裹.zip")
            # Don't silently overwrite a previous zip the user might still need.
            z_counter = 1
            while os.path.exists(final_zip_path):
                final_zip_path = os.path.join(zip_out_dir, f"工作站批次產出包裹_{z_counter}.zip")
                z_counter += 1
            try:
                with zipfile.ZipFile(final_zip_path, "w", zipfile.ZIP_DEFLATED) as z_file:
                    for f_path in converted_output_files:
                        z_file.write(f_path, os.path.basename(f_path))
                log_callback(f"🎁 打包出貨成功: {final_zip_path}\n")
            except Exception as e:
                log_callback(f"❌ 打包失敗: {e}\n")

        return stats

    def _build_command(self, ffmpeg_exe, input_path, output_path, fmt, settings):
        cmd = [ffmpeg_exe, "-y"]
        if settings.get("trim"):
            if settings.get("trim_start"):
                cmd += ["-ss", str(settings["trim_start"])]
            if settings.get("trim_end"):
                cmd += ["-to", str(settings["trim_end"])]
        cmd += ["-i", input_path]

        if self.is_video_format(fmt):
            cmd += self._video_args(fmt, settings)
        else:
            cmd += self._audio_args(fmt, settings)

        cmd.append(output_path)
        return cmd

    def _audio_args(self, fmt, settings):
        args: list[str] = []
        codec = AUDIO_CODECS[fmt][0]

        filters: list[str] = []
        if settings.get("volume", 1.0) != 1.0:
            filters.append(f"volume={settings['volume']}")
        if settings.get("denoise"):
            filters.append("afftdn=nr=12:nt=w")
        if settings.get("norm"):
            filters.append("loudnorm=I=-16:TP=-1.5:LRA=11")
        if settings.get("speed", 1.0) != 1.0:
            filters.append(self._atempo_chain(settings["speed"]))
        if filters:
            args += ["-filter:a", ",".join(filters)]

        sr = settings.get("sample_rate", "保留原始")
        if sr != "保留原始":
            args += ["-ar", sr.split()[0]]

        ch = settings.get("channels", "保留原始")
        if "Mono" in ch:
            args += ["-ac", "1"]
        elif "Stereo" in ch:
            args += ["-ac", "2"]

        args += ["-acodec", codec]
        br = settings.get("bitrate", "192k")
        # Lossless formats (WAV, FLAC) don't accept a bitrate; ffmpeg warns and ignores it.
        if fmt not in ("wav", "flac"):
            args += ["-b:a", br]

        if settings.get("meta_title"):
            args += ["-metadata", f"title={settings['meta_title']}"]
        if settings.get("meta_artist"):
            args += ["-metadata", f"artist={settings['meta_artist']}"]
        if settings.get("meta_album"):
            args += ["-metadata", f"album={settings['meta_album']}"]

        return args

    def _video_args(self, fmt, settings):
        args: list[str] = []
        vinfo = VIDEO_CODECS[fmt]
        args += ["-vcodec", vinfo["vcodec"]]

        if vinfo["vcodec"] == "libx264":
            args += ["-preset", "medium", "-crf", "23"]
        elif vinfo["vcodec"] == "libx265":
            args += ["-preset", "medium", "-crf", "28"]
        elif vinfo["vcodec"] == "libvpx-vp9":
            args += ["-crf", "31", "-b:v", "0"]

        res = settings.get("video_resolution", "保留原始")
        if res in RESOLUTION_MAP:
            args += ["-vf", RESOLUTION_MAP[res]]
        elif vinfo["vcodec"] in ("libx264", "libx265"):
            # libx264/libx265 require even dimensions. When the user hasn't chosen a
            # scale and the source has odd width or height, ffmpeg fails with "width
            # not divisible by 2". Floor to even by default.
            args += ["-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2"]

        vbr = settings.get("video_bitrate", "保留原始")
        if vbr != "保留原始":
            new_args: list[str] = []
            skip_next = False
            for a in args:
                if skip_next:
                    skip_next = False
                    continue
                if a == "-crf":
                    skip_next = True
                    continue
                new_args.append(a)
            args = new_args
            args += ["-b:v", vbr]

        args += vinfo.get("extra", [])

        strip_audio = settings.get("video_strip_audio", False)
        if vinfo["acodec"] is None or strip_audio:
            args += ["-an"]
        else:
            args += ["-acodec", vinfo["acodec"], "-b:a", "192k"]

        if fmt == "gif":
            args += ["-r", "15"]

        return args

    def terminate_current(self):
        if self.current_process:
            try:
                self.current_process.terminate()
            except Exception:
                pass
