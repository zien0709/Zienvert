import customtkinter as ctk
from theme import ThemeConfig

class TabBasic:
    def __init__(self, parent, app):
        self.app = app
        self._build(parent)
        
    def _build(self, parent):
        # ─── Audio formats ───
        card_audio = ctk.CTkFrame(parent, fg_color="transparent")
        card_audio.pack(fill="x", pady=10, padx=15)
        ctk.CTkLabel(card_audio, text="音訊目標格式選擇 (可複選)", font=ThemeConfig.FONT_TITLE_CARD, text_color=self.app.text_title_color).pack(anchor="w", pady=(0, 10))
        
        self.fmt_mp3 = ctk.CTkCheckBox(card_audio, text="轉換為 MP3", font=ThemeConfig.FONT_BODY, text_color=self.app.text_body_color)
        self.fmt_mp3.select()
        self.fmt_mp3.pack(anchor="w", pady=6)
        
        self.fmt_wav = ctk.CTkCheckBox(card_audio, text="轉換為 WAV", font=ThemeConfig.FONT_BODY, text_color=self.app.text_body_color)
        self.fmt_wav.pack(anchor="w", pady=6)
        
        self.fmt_m4a = ctk.CTkCheckBox(card_audio, text="轉換為 M4A (AAC)", font=ThemeConfig.FONT_BODY, text_color=self.app.text_body_color)
        self.fmt_m4a.pack(anchor="w", pady=6)

        self.fmt_flac = ctk.CTkCheckBox(card_audio, text="轉換為 FLAC (無損)", font=ThemeConfig.FONT_BODY, text_color=self.app.text_body_color)
        self.fmt_flac.pack(anchor="w", pady=6)

        self.fmt_ogg = ctk.CTkCheckBox(card_audio, text="轉換為 OGG (Vorbis)", font=ThemeConfig.FONT_BODY, text_color=self.app.text_body_color)
        self.fmt_ogg.pack(anchor="w", pady=6)

        # ─── Video formats ───
        card_video = ctk.CTkFrame(parent, fg_color="transparent")
        card_video.pack(fill="x", pady=10, padx=15)
        ctk.CTkLabel(card_video, text="影片目標格式選擇 (可複選)", font=ThemeConfig.FONT_TITLE_CARD, text_color=self.app.text_title_color).pack(anchor="w", pady=(0, 10))

        self.fmt_mp4 = ctk.CTkCheckBox(card_video, text="轉換為 MP4 (H.264 + AAC)", font=ThemeConfig.FONT_BODY, text_color=self.app.text_body_color)
        self.fmt_mp4.pack(anchor="w", pady=6)

        self.fmt_mp4_h265 = ctk.CTkCheckBox(card_video, text="轉換為 MP4 (H.265/HEVC + AAC)  [較小檔案]", font=ThemeConfig.FONT_BODY, text_color=self.app.text_body_color)
        self.fmt_mp4_h265.pack(anchor="w", pady=6)

        self.fmt_webm = ctk.CTkCheckBox(card_video, text="轉換為 WebM (VP9 + Opus)  [開放格式]", font=ThemeConfig.FONT_BODY, text_color=self.app.text_body_color)
        self.fmt_webm.pack(anchor="w", pady=6)

        self.fmt_gif = ctk.CTkCheckBox(card_video, text="轉換為 GIF 動圖", font=ThemeConfig.FONT_BODY, text_color=self.app.text_body_color)
        self.fmt_gif.pack(anchor="w", pady=6)

        # ─── Video settings ───
        card_vopts = ctk.CTkFrame(parent, fg_color="transparent")
        card_vopts.pack(fill="x", pady=10, padx=15)
        ctk.CTkLabel(card_vopts, text="影片選項", font=ThemeConfig.FONT_TITLE_CARD, text_color=self.app.text_title_color).pack(anchor="w", pady=(0, 10))

        row_res = ctk.CTkFrame(card_vopts, fg_color="transparent")
        row_res.pack(fill="x", pady=4)
        ctk.CTkLabel(row_res, text="解析度:", font=ThemeConfig.FONT_BODY, width=80).pack(side="left")
        self.video_resolution = ctk.CTkComboBox(
            row_res,
            values=["保留原始", "4320p (8K)", "2160p (4K)", "1440p (2K)", "1080p", "720p", "480p", "360p"],
            width=180,
            font=ThemeConfig.FONT_BODY
        )
        self.video_resolution.set("保留原始")
        self.video_resolution.pack(side="left", padx=5)

        row_vbr = ctk.CTkFrame(card_vopts, fg_color="transparent")
        row_vbr.pack(fill="x", pady=4)
        ctk.CTkLabel(row_vbr, text="影片位元率:", font=ThemeConfig.FONT_BODY, width=80).pack(side="left")
        self.video_bitrate = ctk.CTkComboBox(
            row_vbr,
            values=["保留原始", "20M", "10M", "8M", "5M", "3M", "2M", "1M", "500k"],
            width=180,
            font=ThemeConfig.FONT_BODY
        )
        self.video_bitrate.set("保留原始")
        self.video_bitrate.pack(side="left", padx=5)

        self.video_strip_audio = ctk.CTkCheckBox(card_vopts, text="靜音 (移除音軌)", font=ThemeConfig.FONT_BODY, text_color=self.app.text_body_color)
        self.video_strip_audio.pack(anchor="w", pady=6)

    def get_target_formats(self) -> list[str]:
        """Collect all selected formats as a list of format identifiers."""
        formats = []
        if self.fmt_mp3.get(): formats.append("mp3")
        if self.fmt_wav.get(): formats.append("wav")
        if self.fmt_m4a.get(): formats.append("m4a")
        if self.fmt_flac.get(): formats.append("flac")
        if self.fmt_ogg.get(): formats.append("ogg")
        # Video formats
        if self.fmt_mp4.get(): formats.append("mp4")
        if self.fmt_mp4_h265.get(): formats.append("mp4_h265")
        if self.fmt_webm.get(): formats.append("webm")
        if self.fmt_gif.get(): formats.append("gif")
        return formats

    def get_video_settings(self) -> dict:
        return {
            "resolution": self.video_resolution.get(),
            "video_bitrate": self.video_bitrate.get(),
            "strip_audio": bool(self.video_strip_audio.get()),
        }
