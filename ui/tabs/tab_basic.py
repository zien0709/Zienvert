import customtkinter as ctk
from tkinterdnd2 import DND_FILES
from ..theme import ThemeConfig
import os


class TabBasic(ctk.CTkFrame):
    def __init__(self, master, app_root):
        super().__init__(master)
        self.app_root = app_root

        self.configure(fg_color=ThemeConfig.COLOR_CARD, corner_radius=10)

        # --- 左側：音頻格式 ---
        left_card = ctk.CTkFrame(self, fg_color="transparent")
        left_card.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        ctk.CTkLabel(left_card, text="🎵 音頻格式", font=ThemeConfig.FONT_SECTION).pack(anchor="w")
        self.fmt_mp3 = ctk.CTkCheckBox(left_card, text="MP3 (最通用)", onvalue=True, offvalue=False)
        self.fmt_mp3.select()
        self.fmt_mp3.pack(anchor="w", pady=(10, 5))

        self.fmt_wav = ctk.CTkCheckBox(left_card, text="WAV (無損)", onvalue=True, offvalue=False)
        self.fmt_wav.pack(anchor="w", pady=5)

        self.fmt_m4a = ctk.CTkCheckBox(left_card, text="M4A (蘋果優化)", onvalue=True, offvalue=False)
        self.fmt_m4a.pack(anchor="w", pady=5)

        self.fmt_flac = ctk.CTkCheckBox(left_card, text="FLAC (無損壓縮)", onvalue=True, offvalue=False)
        self.fmt_flac.pack(anchor="w", pady=5)

        self.fmt_ogg = ctk.CTkCheckBox(left_card, text="OGG (開源格式)", onvalue=True, offvalue=False)
        self.fmt_ogg.pack(anchor="w", pady=5)

        # --- 右側：影片格式 ---
        right_card = ctk.CTkFrame(self, fg_color="transparent")
        right_card.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        ctk.CTkLabel(right_card, text="🎬 影片格式", font=ThemeConfig.FONT_SECTION).pack(anchor="w")
        self.fmt_mp4 = ctk.CTkCheckBox(right_card, text="MP4 (H.264)", onvalue=True, offvalue=False)
        self.fmt_mp4.pack(anchor="w", pady=(10, 5))

        self.fmt_mp4_h265 = ctk.CTkCheckBox(right_card, text="MP4 (H.265/HEVC)", onvalue=True, offvalue=False)
        self.fmt_mp4_h265.pack(anchor="w", pady=5)

        self.fmt_webm = ctk.CTkCheckBox(right_card, text="WebM (VP9)", onvalue=True, offvalue=False)
        self.fmt_webm.pack(anchor="w", pady=5)

        self.fmt_gif = ctk.CTkCheckBox(right_card, text="GIF (動圖)", onvalue=True, offvalue=False)
        self.fmt_gif.pack(anchor="w", pady=5)

        # --- 影片進階選項 ---
        self.lbl_video_opts = ctk.CTkLabel(right_card, text="影片選項:", font=ThemeConfig.FONT_BODY)
        self.lbl_video_opts.pack(anchor="w", pady=(15, 5))

        self.cbo_resolution = ctk.CTkComboBox(
            right_card,
            values=["原畫", "1080p", "720p", "480p", "360p"],
            width=200
        )
        self.cbo_resolution.set("原畫")
        self.cbo_resolution.pack(anchor="w", pady=5)

        self.cbo_bitrate = ctk.CTkComboBox(
            right_card,
            values=["自動", "1M", "2M", "4M", "8M", "16M"],
            width=200
        )
        self.cbo_bitrate.set("自動")
        self.cbo_bitrate.pack(anchor="w", pady=5)

        self.chk_strip_audio = ctk.CTkCheckBox(
            right_card,
            text="靜音 (移除音軌)",
            onvalue=True,
            offvalue=False
        )
        self.chk_strip_audio.pack(anchor="w", pady=5)

    def get_target_formats(self) -> list:
        formats = []
        if self.fmt_mp3.get(): formats.append("mp3")
        if self.fmt_wav.get(): formats.append("wav")
        if self.fmt_m4a.get(): formats.append("m4a")
        if self.fmt_flac.get(): formats.append("flac")
        if self.fmt_ogg.get(): formats.append("ogg")
        if self.fmt_mp4.get(): formats.append("mp4")
        if self.fmt_mp4_h265.get(): formats.append("mp4_h265")
        if self.fmt_webm.get(): formats.append("webm")
        if self.fmt_gif.get(): formats.append("gif")
        return formats

    def get_video_settings(self) -> dict:
        return {
            "video_resolution": self.cbo_resolution.get(),
            "video_bitrate": self.cbo_bitrate.get(),
            "strip_audio": bool(self.chk_strip_audio.get()),
        }
