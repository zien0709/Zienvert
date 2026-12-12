import customtkinter as ctk

from theme import ThemeConfig
from ui.common import checkbox, combobox, field_label, section


class TabBasic:
    """Format picker. Flat sections inside the always-visible inspector."""

    def __init__(self, parent, app):
        self.app = app
        self.frame = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
        self.frame.grid_columnconfigure(0, weight=1)
        self._build()

    def _build(self):
        audio = section(self.frame, self.app, "音訊格式 · AUDIO")
        self.fmt_mp3 = checkbox(audio, self.app, "MP3 — 最通用", selected=True)
        self.fmt_wav = checkbox(audio, self.app, "WAV — 無損")
        self.fmt_m4a = checkbox(audio, self.app, "M4A — AAC")
        self.fmt_flac = checkbox(audio, self.app, "FLAC — 無損壓縮")
        self.fmt_ogg = checkbox(audio, self.app, "OGG — Vorbis")
        for widget in (
            self.fmt_mp3,
            self.fmt_wav,
            self.fmt_m4a,
            self.fmt_flac,
            self.fmt_ogg,
        ):
            widget.pack(anchor="w", pady=3)

        video = section(self.frame, self.app, "影片格式 · VIDEO")
        self.fmt_mp4 = checkbox(video, self.app, "MP4 — H.264")
        self.fmt_mp4_h265 = checkbox(video, self.app, "MP4 — H.265 / HEVC")
        self.fmt_webm = checkbox(video, self.app, "WebM — VP9")
        self.fmt_gif = checkbox(video, self.app, "GIF — 動圖")
        for widget in (
            self.fmt_mp4,
            self.fmt_mp4_h265,
            self.fmt_webm,
            self.fmt_gif,
        ):
            widget.pack(anchor="w", pady=3)

        options = section(self.frame, self.app, "影片選項 · VIDEO OPTIONS")
        grid = ctk.CTkFrame(options, fg_color="transparent", corner_radius=0)
        grid.pack(fill="x")
        grid.grid_columnconfigure(0, weight=1, uniform="opt")
        grid.grid_columnconfigure(1, weight=1, uniform="opt")

        sr_box = ctk.CTkFrame(grid, fg_color="transparent", corner_radius=0)
        sr_box.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        field_label(sr_box, "解析度", self.app).pack(fill="x", pady=(0, 3))
        self.cbo_resolution = combobox(
            sr_box, self.app, ["保留原始", "1080p", "720p", "480p", "360p"]
        )
        self.cbo_resolution.set("保留原始")
        self.cbo_resolution.pack(fill="x")

        br_box = ctk.CTkFrame(grid, fg_color="transparent", corner_radius=0)
        br_box.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        field_label(br_box, "影片位元率", self.app).pack(fill="x", pady=(0, 3))
        self.cbo_bitrate = combobox(
            br_box, self.app, ["保留原始", "1M", "2M", "4M", "8M", "16M"]
        )
        self.cbo_bitrate.set("保留原始")
        self.cbo_bitrate.pack(fill="x")

        self.chk_strip_audio = checkbox(options, self.app, "移除音軌（靜音）")
        self.chk_strip_audio.pack(anchor="w", pady=(10, 0))

        ctk.CTkLabel(
            self.frame,
            text="純音訊來源會自動略過影片格式，不會讓 FFmpeg 產生空影像串流。",
            font=ThemeConfig.FONT_SMALL,
            text_color=ThemeConfig.COLOR_INACTIVE,
            justify="left",
            wraplength=300,
            anchor="w",
        ).pack(fill="x")

    def get_target_formats(self) -> list[str]:
        formats: list[str] = []
        if self.fmt_mp3.get():
            formats.append("mp3")
        if self.fmt_wav.get():
            formats.append("wav")
        if self.fmt_m4a.get():
            formats.append("m4a")
        if self.fmt_flac.get():
            formats.append("flac")
        if self.fmt_ogg.get():
            formats.append("ogg")
        if self.fmt_mp4.get():
            formats.append("mp4")
        if self.fmt_mp4_h265.get():
            formats.append("mp4_h265")
        if self.fmt_webm.get():
            formats.append("webm")
        if self.fmt_gif.get():
            formats.append("gif")
        return formats

    def get_video_settings(self) -> dict:
        return {
            "video_resolution": self.cbo_resolution.get(),
            "video_bitrate": self.cbo_bitrate.get(),
            "video_strip_audio": bool(self.chk_strip_audio.get()),
        }
